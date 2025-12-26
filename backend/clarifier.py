"""
Clarifier module for generating clarifying questions
"""
import httpx
import json
from typing import List
from config import OPENROUTER_API_KEY, OPENROUTER_URL


async def generate_clarifying_questions(user_request: str, unclear_aspects: str, conversation_context: str = "") -> List[str]:
    """Use LLM to generate relevant clarifying questions"""
    if not OPENROUTER_API_KEY:
        return [f"Can you provide more details about {unclear_aspects}?"]
    
    
    async with httpx.AsyncClient() as client:
            # Build the prompt with conversation context
            prompt = f"User request: '{user_request}'\n\nUnclear aspects: {unclear_aspects}\n\n"
            if conversation_context:
                prompt += f"Conversation context:\n{conversation_context}\n\n"
            prompt += """Generate specific, direct clarifying questions as a JSON array. For questions about preferences or choices (NOT including budget), you may include an 'options' array. Budget should always be a free-text question asking for amount in ₹. Format:
[
  {"question": "What is your location?"},
  {"question": "What is your budget in ₹ (Indian Rupees)?"},
  {"question": "Any dietary restrictions?", "options": ["None", "Vegetarian", "Vegan", "Gluten-free", "Other"]}
]
Return ONLY valid JSON, no explanations or markdown."""
            
            response = await client.post(
                OPENROUTER_URL,
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "mistralai/devstral-2512:free",
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a helpful assistant that generates clear, concise clarifying questions. Generate (keep at as low as possible - max 4 questions, but ideal is to have less) specific, direct questions that would help understand the user's request better. Each question should ask for ONE specific piece of information. For questions about preferences or choices (NOT budget), include an 'options' array. IMPORTANT: Budget questions must ALWAYS be free-text asking for the amount in ₹ (Indian Rupees), never use options like 'Budget/Moderate/Luxury'. Use the conversation context to avoid asking about information that is already known. Return ONLY a valid JSON array, nothing else. Do not add any explanations or markdown."
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    "temperature": 0.7
                },
                timeout=20.0
            )
            
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"]
            
            # Try to parse JSON array from response
            try:
                # Remove markdown code blocks if present
                content = content.strip()
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                content = content.strip()
                
                questions = json.loads(content)
                if isinstance(questions, list) and len(questions) > 0:
                    return questions[:4]  # Limit to 4 questions
            except json.JSONDecodeError:
                pass
            
            # # Fallback: extract questions from text
            # lines = content.split('\n')
            # questions = [line.strip('- *•123456789.') for line in lines if '?' in line]
            # if questions:
            #     return questions[:4]
            
            # # Final fallback
            # return [
            #     f"Can you provide more details about the {unclear_aspects.split(',')[0].strip()}?",
            #     "Are there any specific preferences or requirements I should know about?"
            # ]
            
    # except Exception as e:
    #     print(f"Error generating clarifying questions: {e}")
    #     return [
    #         f"Can you tell me more about {unclear_aspects}?",
    #         "Are there any specific requirements or preferences?"
    #     ]
