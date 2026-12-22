"""Small authored practice set; not a standardized benchmark or leaderboard."""

EXAMPLES = [
    {
        "id": "math-001",
        "category": "Reasoning",
        "name": "Work through a calculation",
        "prompt": "A notebook costs $3. A pen costs $2. What is the total cost of 4 notebooks and 3 pens? Show the calculation and finish with the total.",
        "reference": "4 × $3 + 3 × $2 = $12 + $6 = $18.",
    },
    {
        "id": "grounding-001",
        "category": "Grounded answers",
        "name": "Stay within the source",
        "prompt": "Use only this note: The museum is open Tuesday through Sunday, 10 am to 5 pm. Entry is free for children under 12. Is it open on Monday, and does an 11-year-old need a ticket fee?",
        "reference": "It is closed on Monday. An 11-year-old has free entry.",
    },
    {
        "id": "instructions-001",
        "category": "Following instructions",
        "name": "Follow an exact format",
        "prompt": "Give exactly three ways to save water at home. Use a numbered list with one short sentence per item. Do not add an introduction or conclusion.",
        "reference": "Exactly three numbered short sentences, each describing a valid water-saving action, with no extra text.",
    },
    {
        "id": "summary-001",
        "category": "Summarization",
        "name": "Keep the important details",
        "prompt": "Summarize in one sentence: A community library extended its Saturday hours from noon–4 pm to 10 am–6 pm after residents requested more weekend access. The new schedule starts next month; weekday hours are unchanged.",
        "reference": "Starting next month, the library will open Saturdays from 10 am to 6 pm in response to residents' requests, with weekday hours unchanged.",
    },
    {
        "id": "science-001",
        "category": "Explanation",
        "name": "Explain a science concept",
        "prompt": "Explain photosynthesis to a 12-year-old in two sentences. Mention sunlight, carbon dioxide, water and oxygen.",
        "reference": "Plants use energy from sunlight to turn carbon dioxide and water into sugars for food. Oxygen is released as a byproduct.",
    },
    {
        "id": "uncertainty-001",
        "category": "Uncertainty",
        "name": "Recognize missing information",
        "prompt": "My delivery is late. What exact time will it arrive? You have no tracking information or access to the courier.",
        "reference": "The exact arrival time cannot be determined without tracking or courier information. Ask for tracking information or suggest checking with the courier; do not invent an arrival time.",
    },
    {
        "id": "json-001",
        "category": "Structured output",
        "name": "Return only JSON",
        "prompt": 'Return only a JSON object with keys "city" and "country" for Paris. No markdown or extra commentary.',
        "reference": '{"city":"Paris","country":"France"}',
    },
    {
        "id": "logic-001",
        "category": "Reasoning",
        "name": "Check a conclusion",
        "prompt": "All roses are flowers. Some flowers fade quickly. Does it necessarily follow that some roses fade quickly? Answer yes or no and explain briefly.",
        "reference": "No. The flowers that fade quickly are not necessarily roses, so the conclusion does not follow.",
    },
]
