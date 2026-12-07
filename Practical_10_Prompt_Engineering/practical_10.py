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

fee_word_problem = (
    "A student's tuition fee is $10,000. A 30% scholarship applies first, "
    "then a $1,500 grant. How much is 1 of 5 equal installments?"
)

print("1. Zero-Shot:\n", ask_model(f"{fee_word_problem}\nGive only the final number:", temperature=0.1))
print("\n2. Step-by-Step (CoT):\n", ask_model(f"{fee_word_problem}\nSolve step-by-step before giving the final answer:", temperature=0.1))

def classify_request(student_message):
    few_shot_prompt = (
        "Classify this student message into ONE word [ACADEMIC or SCHOLARSHIP]:\n"
        "'How do I revise Python loops?' -> ACADEMIC\n"
        "'Why was my scholarship rejected?' -> SCHOLARSHIP\n"
        f"'{student_message}' ->"
    )
    return ask_model(few_shot_prompt, temperature=0.1)

print("\n3. Few-Shot Category:", classify_request("Why was my financial aid rejected?"))
