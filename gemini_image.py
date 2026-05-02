from google import genai
import base64

client = genai.Client(api_key="GEMINI_API_KEY")


def generate_food_image(prompt: str):
    response = client.models.generate_content(
        model="gemini-2.5-flash-image",
        contents=f"Generate a realistic food image of: {prompt}"
    )

    # Try to extract image bytes (real format)
    for part in response.candidates[0].content.parts:
        if hasattr(part, "inline_data") and part.inline_data:
            image_bytes = part.inline_data.data
            base64_img = base64.b64encode(image_bytes).decode("utf-8")
            return f"data:image/png;base64,{base64_img}"

    return None