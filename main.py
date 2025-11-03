"""
Main entry point for RAG Chatbot
Simple CLI interface for user interaction
"""

import json
import rag_service


def main():
    """Main chat loop"""
    print("\n" + "="*80)
    print("   Enhanced RAG Chatbot with Multi-modal Support")
    print("="*80)
    print("\nCommands:")
    print("  • Type your question")
    print("  • 'test' - Test connections")
    print("  • 'inspect' - View index samples")
    print("  • 'exit' - Exit")
    print("="*80)
    
    # Import config to check validation
    import config as cfg
    
    # Validate configuration
    if not cfg.validate_config():
        print("\n  Please fix .env file before continuing.\n")
        return
    
    # Initial test
    if not rag_service.test_connection():
        print("\n  Some tests failed. Check your settings.")
        return
    
    # Chat loop
    while True:
        try:
            user_input = input("\n You: ").strip()
            
            if not user_input:
                continue
            
            # Exit
            if user_input.lower() in ["exit", "quit", "q"]:
                print("\n Goodbye!\n")
                break
            
            # Test
            if user_input.lower() == "test":
                rag_service.test_connection()
                continue
            
            # Inspect
            if user_input.lower() == "inspect":
                rag_service.inspect_index_schema()
                continue
            
            # Process query
            result = rag_service.process_multimodal_query(user_input)
            
            # Display response
            print("\n" + "="*80)
            print("  RESPONSE:")
            print("="*80)
            print(json.dumps(result, indent=2, ensure_ascii=False))
            print("="*80 + "\n")
            
        except KeyboardInterrupt:
            print("\n\n  Interrupted. Type 'exit' to quit.\n")
            continue
        except Exception as e:
            print(f"\n Error: {str(e)}\n")


if __name__ == "__main__":
    main()