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

advisor_rules = (
    "You are StudyBuddy, a friendly college advisor. "
    "Answer academic, exam, and scholarship questions in 3 short bullet points."
)

def is_college_topic(student_question):
    check_prompt = f"Is this about college studies, exams, or scholarships? Reply YES or NO only.\n{student_question}"
    verdict = ask_model(check_prompt, temperature=0.1)
    return "YES" in verdict.upper()

def ask_advisor(student_question, extra_context=""):
    if not is_college_topic(student_question):
        return "Sorry, I can only help with college academic, exam, and scholarship questions."

    full_prompt = f"{student_question}\n{extra_context}".strip()
    return ask_model(full_prompt, system_prompt=advisor_rules, temperature=0.2)

print("In-Domain Question:\n", ask_advisor("What is recursion in Python and why do we need a base case?"))
print("\nOff-Topic Question:\n", ask_advisor("How do I bake a chocolate cake?"))
