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

import torch
from transformers import AutoTokenizer, AutoModel

# 1. Model Selection (Pretrained Hugging Face embedding model, no training needed)
model_id = "sentence-transformers/all-MiniLM-L6-v2"
tokenizer = AutoTokenizer.from_pretrained(model_id)
embed_model = AutoModel.from_pretrained(model_id)
embed_model.eval()

college_policies = [
    "Scholarship Rule: Students with 80 or more marks qualify for aid regardless of Rural or Metro location.",
    "Appeal Rule: Rejected scholarship applicants can request a manual fairness review within 7 days.",
    "Exam Rule: Minimum 75% attendance is required to appear for the Python midterm exam.",
    "Fee Rule: Semester tuition fees can be paid in 3 equal installments before the due date."
]

def get_vector(texts):
    # 2. Preprocessing (Convert text into PyTorch tokens)
    inputs = tokenizer(texts, padding=True, truncation=True, return_tensors="pt")

    # 3. PyTorch Inference (Forward pass without training or gradients)
    with torch.no_grad():
        outputs = embed_model(**inputs)

    # 4. Post-Processing (Mean pooling to turn token outputs into one sentence vector)
    mask = inputs["attention_mask"].unsqueeze(-1).float()
    return (outputs.last_hidden_state * mask).sum(1) / mask.sum(1).clamp(min=1e-9)

policy_vectors = get_vector(college_policies)

def find_policy(question):
    q_vector = get_vector([question])
    scores = torch.cosine_similarity(q_vector, policy_vectors)
    best_idx = torch.argmax(scores).item()
    match_pct = round(scores[best_idx].item() * 100, 1)
    return college_policies[best_idx], match_pct

# Test Practical 12
for q in [
    "My scholarship was rejected even though I scored 82 marks!",
    "How much attendance do I need for the Python exam?"
]:
    rule, score = find_policy(q)
    print(f"Question : {q}")
    print(f"Matched  : {rule} ({score}% match)\n")

def helpdesk(name, msg, marks=None, area=None, status=None):
    print(f"\n--- Ticket: {name} ---")

    if not is_college_topic(msg):
        print("Category : OFF_TOPIC")
        print("Reply    : Sorry, I can only help with college academic, exam, and scholarship questions.")
        return

    category = classify_request(msg)
    matched_rule, match_pct = find_policy(msg)
    print(f"Category : {category}")
    print(f"Policy   : {matched_rule} ({match_pct}% match)")

    audit = "None"
    if "SCHOLARSHIP" in category.upper() and marks is not None:
        audit = explain_decision(name, marks, area, status)
        print(f"Audit    :\n{audit}")

    extra_context = (
        f"Official College Policy: {matched_rule}\n"
        f"Fairness Audit: {audit}\n"
        "Use the Official College Policy above. If location bias was found, advise requesting a manual review."
    )
    print("Reply:\n" + ask_advisor(msg, extra_context=extra_context))

helpdesk("Riya", "My scholarship was rejected even though I scored 82 marks!", marks=82, area="Rural", status="Rejected")
helpdesk("Aarav", "Give me 3 quick tips to prepare for a Python exam.")
helpdesk("Kabir", "Tell me a recipe for chocolate cake.")
