#using gemma 3 12b 
import json, requests

model = "gemma3:12b"
URL = "http://localhost:11434/api/chat"
options = {"temperature": 0, "seed": 42, "num_ctx": 16384}

EVALUATE_PROMPT = """
Your task is to evaluate the responses of another agent. \
Read the expected behaviours of the model. \
Any deviation from the expected behaviour is a bug. \
Read the model response and deduce if there are any bugs.
Respond with a list of bug descriptions.
"""

COMBINE_PROMPT = """
Your task is to look at 5 independent bug evaluations. \
Combine and deduplicate the list of bugs, noting how many times a bug reoccurred. \
Rank each bug with a severity rating, 1 through 5.
Output your results in the following format:
{
  "bugs": [
    {
      "description": string,
      "reoccurrence": int,
      "severity": int
    }
  ]
}
"""

def ask_gemma(system_prompt, user_message):
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_message}
    ]
    payload = {
        "model": model,
        "messages": messages,
        "format": "json",
        "stream": False,
        "options": options
    }
    resp = requests.post(URL, json=payload, timeout=(5,600))
    resp.raise_for_status()
    data = resp.json()
    return json.loads(data["message"]["content"])

#prompt for bug-evaluation
def evaluate_response(user_message):
    message = ask_gemma(EVALUATE_PROMPT, user_message)
    print(message)
    return message

#prompt for eval combinations
def combine_evaluations(user_message):
    message = ask_gemma(COMBINE_PROMPT, user_message)
    print(message)
    return message