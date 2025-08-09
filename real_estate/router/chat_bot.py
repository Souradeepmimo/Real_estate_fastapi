import os
import re
import ast
import httpx
from dotenv import load_dotenv
from fastapi import APIRouter, HTTPException
from real_estate import schemas  # assumes ChatRequest is defined

router = APIRouter(tags=['ChatBot'])

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

@router.post("/chat")
async def chatbot(request: schemas.ChatRequest):
    try:
        prompt = f"""
        You are a friendly and helpful real estate assistant.

        Your task is to:
        1. Understand the user's intent about renting or buying a property.
        2. Respond briefly in a human-like, warm tone to acknowledge their request.
        3. Then extract and return a valid Python dictionary with possible keys: 'location', 'property_type', 'max_price'.
        4. Make sure the dictionary is on a new line and is the last part of your response.

        Example:
        Input: I'm looking for a villa in Mumbai below 50000.
        Output:
        Got it! Looking for a villa in Mumbai under 50000. Let me find some great options for you!
        {{'location': 'Mumbai', 'property_type': 'villa', 'max_price': 50000}}
       
        User: {request.message}
        """

        # Step 1: Call Groq API
        async with httpx.AsyncClient() as client:
            groq_response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "llama3-70b-8192",
                    "messages": [
                        {"role": "system", "content": "You extract structured filters from user property queries."},
                        {"role": "user", "content": prompt}
                    ]
                }
            )

        if groq_response.status_code != 200:
            raise HTTPException(status_code=groq_response.status_code, detail=f"Error from Groq API: {groq_response.text}")

        bot_reply = groq_response.json()["choices"][0]["message"]["content"].strip()
        print("BOT RAW REPLY:\n", bot_reply)

        # Step 2: Extract the dictionary part using regex
        match = re.search(r"\{.*?\}", bot_reply, re.DOTALL)
        if not match:
            raise HTTPException(status_code=500, detail="Could not extract dictionary from bot reply.")

        dict_string = match.group(0)
        assistant_message = bot_reply[:match.start()].strip()

        # Step 3: Parse the dictionary safely
        try:
            filters = ast.literal_eval(dict_string)
        except Exception:
            try:
                filters = json.loads(dict_string.replace("'", '"'))
            except Exception as e:
                raise HTTPException(status_code=500, detail=f"Failed to parse dictionary: {str(e)}")

        # Step 4: Call your internal filter API with extracted filters
        async with httpx.AsyncClient() as client2:
            property_response = await client2.post("http://localhost:8000/filterproperties", json=filters)

        if property_response.status_code != 200:
            return {
                "assistant_message":  "Oops! I couldn't find any matching properties. Can I suggest something else?",
                "filters_used": filters,
                "matched_properties": []
            }


        matched_properties = property_response.json()

        # Step 5: Return full response with assistant message
        return {
            "assistant_message": assistant_message,
            "filters_used": filters,
            "matched_properties": matched_properties
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")
