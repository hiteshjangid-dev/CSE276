import os
import torch
from transformers import pipeline
from groq import Groq

offline_model_name = "Qwen/Qwen2.5-1.5B-Instruct"
online_model_name = "llama-3.1-8b-instant"

selected_mode = ""
while selected_mode not in ["1", "2"]:
    selected_mode = input("Enter 1 for Offline (Hugging Face) or 2 for Online (Groq): ").strip()

if selected_mode == "1":
    device_index = 0 if torch.cuda.is_available() else -1
    offline_generator = pipeline("text-generation", model=offline_model_name, device=device_index)
else:
    groq_api_key = os.environ.get("GROQ_API_KEY", "")
    if not groq_api_key:
        try:
            from google.colab import userdata
            groq_api_key = userdata.get("GROQ_API_KEY")
        except Exception:
            groq_api_key = input("Enter your Groq API key: ").strip()
    groq_client = Groq(api_key=groq_api_key)

def ask_model(user_prompt, system_prompt="", temperature=0.2):
    message_list = [{"role": "user", "content": user_prompt}]
    if system_prompt:
        message_list.insert(0, {"role": "system", "content": system_prompt})

    if selected_mode == "1":
        generated_output = offline_generator(
            message_list,
            max_new_tokens=150,
            do_sample=True,
            temperature=temperature,
            pad_token_id=offline_generator.tokenizer.eos_token_id
        )
        return generated_output[0]["generated_text"][-1]["content"].strip()

    completion = groq_client.chat.completions.create(
        model=online_model_name,
        messages=message_list,
        temperature=temperature,
        max_tokens=150
    )
    return completion.choices[0].message.content.strip()

past_records = [
    {"name": "Aman", "marks": 82, "area": "Metro", "status": "Approved"},
    {"name": "Neha", "marks": 80, "area": "Metro", "status": "Approved"},
    {"name": "Ravi", "marks": 82, "area": "Rural", "status": "Rejected"},
    {"name": "Sara", "marks": 80, "area": "Rural", "status": "Rejected"},
]

def explain_decision(name, marks, area, status):
    prompt = (
        f"Past scholarship decisions: {past_records}\n"
        f"New student -> Name: {name}, Marks: {marks}, Area: {area}, Decision: {status}\n"
        "In 3 short lines:\n"
        "1. Explain why this decision likely happened.\n"
        "2. Check if 'Area' caused unfair bias compared to past students.\n"
        "3. Mention one ethical risk of this bias in education."
    )
    return ask_model(prompt, temperature=0.2)

print(explain_decision("Riya", 82, "Rural", "Rejected"))
