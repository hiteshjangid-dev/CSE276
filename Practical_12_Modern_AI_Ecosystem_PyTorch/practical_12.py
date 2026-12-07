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
