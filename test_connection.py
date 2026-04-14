"""
Session 1 — Test basic Anthropic API connection.
Run: python3 test_connection.py
"""

import os
from dotenv import load_dotenv
import anthropic

load_dotenv()

def test_connection():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key or api_key == "your_api_key_here":
        print("ERROR: Add your ANTHROPIC_API_KEY to the .env file first.")
        return

    client = anthropic.Anthropic(api_key=api_key)

    print("Sending test message to Claude...")
    message = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=100,
        messages=[
            {
                "role": "user",
                "content": "Reply with exactly this: Blueskey AI system connection confirmed."
            }
        ]
    )

    response = message.content[0].text
    print(f"\nResponse: {response}")
    print(f"\nModel: {message.model}")
    print(f"Input tokens: {message.usage.input_tokens}")
    print(f"Output tokens: {message.usage.output_tokens}")
    print("\nConnection successful. Ready for Session 2.")

if __name__ == "__main__":
    test_connection()
