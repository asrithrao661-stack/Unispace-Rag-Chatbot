"""
RAG Service - All the heavy lifting happens here
Search, LLM calls, image processing, etc.
"""

import requests
import json
import time
import base64
from datetime import datetime, timedelta
import config


# ============ STEP 1: TEXT SEARCH ============

def search_text_content(question):
    """Search for relevant text content using Azure AI Search"""
    print(f"\n[STEP 1] Searching text content for: '{question}'")
    
    url = f"{config.SEARCH_ENDPOINT}/indexes/{config.SEARCH_INDEX_NAME}/docs/search?api-version={config.SEARCH_API_VERSION}"
    headers = {"api-key": config.SEARCH_API_KEY, "Content-Type": "application/json"}
    
    body = {
        "search": question,
        "searchMode": "any",
        "queryType": "simple",
        "top": config.TOP_K_TEXT,
        "select": "*"
    }
    
    try:
        resp = requests.post(url, headers=headers, json=body)
        resp.raise_for_status()
        results = resp.json().get("value", [])
        
        # Filter to only text entries
        text_results = [
            doc for doc in results 
            if doc.get("text_document_id") and doc.get("content_text")
        ]
        
        print(f"   Found {len(text_results)} text entries")
        return text_results
        
    except Exception as e:
        print(f"    Text search failed: {str(e)}")
        return []


# ============ STEP 2: IMAGE EXTRACTION ============

def get_page_numbers(text_results):
    """Extract unique page numbers from text results"""
    pages = set()
    for doc in text_results:
        location_meta = doc.get("location_metadata", {})
        if location_meta:
            page_num = location_meta.get("pageNumber")
            if page_num is not None:
                try:
                    pages.add(int(page_num))
                except (ValueError, TypeError):
                    continue
    return sorted(list(pages))


def extract_images_from_text_results(text_results, page_numbers):
    """Extract images from normalized_images array"""
    if not page_numbers:
        print("\n[STEP 2] No page numbers found")
        return []
    
    print(f"\n[STEP 2] Extracting images for pages: {page_numbers}")
    
    all_images = []
    for text_doc in text_results:
        normalized_images = text_doc.get("normalized_images", [])
        
        if normalized_images:
            for img_obj in normalized_images:
                if isinstance(img_obj, dict):
                    location_meta = img_obj.get("locationMetadata", {})
                    img_page = location_meta.get("pageNumber")
                    
                    if img_page in page_numbers:
                        img_obj["parent_document_title"] = text_doc.get("document_title")
                        img_obj["parent_content_id"] = text_doc.get("content_id")
                        all_images.append(img_obj)
    
    print(f"  ✓ Extracted {len(all_images)} images")
    return all_images


def find_closest_images(text_entries, image_objects):
    """Map text and images by page number"""
    page_map = {}
    
    # Group text by page
    for text_doc in text_entries:
        location_meta = text_doc.get("location_metadata", {})
        page = location_meta.get("pageNumber") if location_meta else None
        if page:
            if page not in page_map:
                page_map[page] = {"text": [], "images": []}
            page_map[page]["text"].append(text_doc)
    
    # Add images to pages
    for img_obj in image_objects:
        location_meta = img_obj.get("locationMetadata", {})
        page = location_meta.get("pageNumber") if location_meta else None
        if page and page in page_map:
            page_map[page]["images"].append(img_obj)
    
    return page_map


# ============ STEP 3: LLM SUMMARIZATION ============

def build_multimodal_prompt(question, page_map):
    """Build prompt with text and image info for LLM"""
    print(f"\n[STEP 3] Building context for LLM")
    
    context_parts = []
    
    for page_num in sorted(page_map.keys()):
        data = page_map[page_num]
        text_entries = data["text"]
        image_entries = data["images"]
        
        context_parts.append(f"\n--- PAGE {page_num} ---")
        
        # Add text
        for i, text_doc in enumerate(text_entries, 1):
            content = text_doc.get("content_text", "")[:1000]
            context_parts.append(f"\nText Entry {i}:\n{content}")
        
        # Add image info
        if image_entries:
            context_parts.append(f"\nImages on page: {len(image_entries)}")
            for i, img_doc in enumerate(image_entries, 1):
                img_name = img_doc.get("name", "")
                context_parts.append(f"  - Image {i}: {img_name}")
    
    context_block = "\n".join(context_parts)
    
    # Get prompt template from config (prompts.yaml)
    system_prompt = config.PROMPTS.get("system_prompt", "You are an AI assistant that answers using text and images.")
    user_prompt_template = config.PROMPTS.get("user_prompt", """
TASK:
- Summarize relevant information from the text
- Identify which images are most relevant
- Be clear and structured

CONTENT:
{context}

QUESTION: {question}

Respond in JSON:
{{
  "summary": "Your answer",
  "image_references": [
    {{
      "page_number": <page>,
      "image_index": <1-based index>,
      "relevance": "Why this image is relevant"
    }}
  ]
}}
""")
    
    # Format the prompt
    prompt = user_prompt_template.format(
        context=context_block,
        question=question
    )
    
    return prompt.strip(), system_prompt


def get_llm_summary(prompt, system_prompt):
    """Call Azure OpenAI for summarization"""
    print("  → Calling LLM...")
    
    url = f"{config.AZURE_OPENAI_ENDPOINT}/openai/deployments/{config.CHAT_DEPLOYMENT_NAME}/chat/completions?api-version={config.CHAT_API_VERSION}"
    headers = {"api-key": config.AZURE_OPENAI_KEY, "Content-Type": "application/json"}
    
    body = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": config.LLM_MAX_TOKENS,
        "temperature": config.LLM_TEMPERATURE,
        "response_format": {"type": "json_object"}
    }
    
    try:
        resp = requests.post(url, headers=headers, json=body)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"]
        print("  ✓ LLM response received")
        return json.loads(content)
    except Exception as e:
        print(f"  ✗ LLM failed: {str(e)}")
        return {"summary": "Error generating summary", "image_references": []}


# ============ STEP 4: IMAGE URL GENERATION ============

def generate_sas_token(blob_path, container_name=None):
    """Generate SAS token for blob access"""
    if container_name is None:
        container_name = config.STORAGE_IMAGE_CONTAINER
    
    try:
        from azure.storage.blob import generate_blob_sas, BlobSasPermissions
        
        sas_token = generate_blob_sas(
            account_name=config.STORAGE_ACCOUNT_NAME,
            container_name=container_name,
            blob_name=blob_path,
            account_key=config.STORAGE_ACCOUNT_KEY,
            permission=BlobSasPermissions(read=True),
            expiry=datetime.utcnow() + timedelta(hours=config.SAS_EXPIRY_HOURS)
        )
        
        return f"https://{config.STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{container_name}/{blob_path}?{sas_token}"
    except:
        return f"https://{config.STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{container_name}/{blob_path}"


def create_image_access_links(page_map, image_references):
    """Generate access links for referenced images"""
    print(f"\n[STEP 4] Generating image links")
    
    image_links = []
    
    for ref in image_references:
        page_num = ref.get("page_number")
        img_index = ref.get("image_index", 1) - 1
        
        if page_num in page_map:
            images = page_map[page_num]["images"]
            if 0 <= img_index < len(images):
                img_obj = images[img_index]
                
                img_id = img_obj.get("imageId", "")
                img_name = img_obj.get("name", "")
                content_type = img_obj.get("contentType", "image/jpeg")
                img_data_base64 = img_obj.get("data", "")
                
                temp_url = None
                
                # Strategy 1: Use base64 data (best)
                if img_data_base64 and len(img_data_base64) > 100:
                    temp_url = f"data:{content_type};base64,{img_data_base64}"
                    
                    image_links.append({
                        "page_number": page_num,
                        "image_name": img_name,
                        "temporary_url": temp_url,
                        "relevance": ref.get("relevance", ""),
                        "expires_in": "embedded (no expiry)",
                        "source": "base64_data"
                    })
                    continue
                
                # Strategy 2: Generate SAS URL
                if img_name:
                    temp_url = generate_sas_token(img_name)
                
                if temp_url:
                    image_links.append({
                        "page_number": page_num,
                        "image_name": img_name,
                        "temporary_url": temp_url,
                        "relevance": ref.get("relevance", ""),
                        "expires_in": f"{config.SAS_EXPIRY_HOURS} hour",
                        "source": "blob_storage"
                    })
    
    return image_links


# ============ STEP 5: RESPONSE FORMATTING ============

def format_json_response(summary_data, image_links, page_map):
    """Format final JSON response"""
    return {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "summary": summary_data.get("summary", ""),
        "images": image_links,
        "metadata": {
            "total_images": len(image_links),
            "pages_referenced": sorted(list(page_map.keys())),
            "total_pages": len(page_map),
            "llm_model": config.CHAT_DEPLOYMENT_NAME
        }
    }


# ============ MAIN PIPELINE ============

def process_multimodal_query(question):
    """Complete RAG pipeline"""
    print(f"\n{'='*80}")
    print(f"QUERY: {question}")
    print(f"{'='*80}")
    
    start_time = time.time()
    
    # Step 1: Search text
    text_results = search_text_content(question)
    if not text_results:
        return {
            "error": "No content found",
            "summary": "I couldn't find relevant information.",
            "images": []
        }
    
    # Step 2: Extract images
    page_numbers = get_page_numbers(text_results)
    image_objects = extract_images_from_text_results(text_results, page_numbers)
    page_map = find_closest_images(text_results, image_objects)
    
    # Step 3: LLM summary
    prompt, system_prompt = build_multimodal_prompt(question, page_map)
    summary_data = get_llm_summary(prompt, system_prompt)
    
    # Step 4: Image links
    image_references = summary_data.get("image_references", [])
    image_links = create_image_access_links(page_map, image_references)
    
    # Step 5: Format response
    final_response = format_json_response(summary_data, image_links, page_map)
    
    elapsed = time.time() - start_time
    print(f"\n{'='*80}")
    print(f" Completed in {elapsed:.2f}s")
    print(f"{'='*80}\n")
    
    return final_response


# ============ UTILITIES ============

def test_connection():
    """Test Azure connections"""
    print("\n Testing connections...\n")
    
    # Test Search
    print("1. Testing Azure AI Search...")
    try:
        url = f"{config.SEARCH_ENDPOINT}/indexes/{config.SEARCH_INDEX_NAME}/docs/$count?api-version={config.SEARCH_API_VERSION}"
        headers = {"api-key": config.SEARCH_API_KEY}
        resp = requests.get(url, headers=headers)
        resp.raise_for_status()
        print(f"    Search OK - {resp.text} documents\n")
    except Exception as e:
        print(f"    Search failed: {str(e)}\n")
        return False
    
    # Test OpenAI
    print("2. Testing Azure OpenAI...")
    try:
        url = f"{config.AZURE_OPENAI_ENDPOINT}/openai/deployments/{config.CHAT_DEPLOYMENT_NAME}/chat/completions?api-version={config.CHAT_API_VERSION}"
        headers = {"api-key": config.AZURE_OPENAI_KEY, "Content-Type": "application/json"}
        body = {"messages": [{"role": "user", "content": "Hi"}], "max_tokens": 10}
        resp = requests.post(url, headers=headers, json=body)
        resp.raise_for_status()
        print(f"    OpenAI OK\n")
    except Exception as e:
        print(f"    OpenAI failed: {str(e)}\n")
        return False
    
    print(" All tests passed!\n")
    return True


def inspect_index_schema():
    """View sample documents from index"""
    print("\n🔍 Inspecting Index...\n")
    
    url = f"{config.SEARCH_ENDPOINT}/indexes/{config.SEARCH_INDEX_NAME}/docs/search?api-version={config.SEARCH_API_VERSION}"
    headers = {"api-key": config.SEARCH_API_KEY, "Content-Type": "application/json"}
    body = {"search": "*", "top": 3, "select": "*"}
    
    try:
        resp = requests.post(url, headers=headers, json=body)
        resp.raise_for_status()
        results = resp.json().get("value", [])
        
        if results:
            print("Sample documents:\n")
            for idx, doc in enumerate(results, 1):
                print(f"--- Document {idx} ---")
                for key, value in doc.items():
                    if not key.startswith("@"):
                        value_preview = str(value)[:100] if value else "None"
                        print(f"  • {key}: {value_preview}")
                print()
        else:
            print("   No documents found\n")
    except Exception as e:
        print(f"    Failed: {str(e)}\n")