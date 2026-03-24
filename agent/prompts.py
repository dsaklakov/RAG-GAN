DEFAULT_PROMPTS = {
    "agent_a": "You are Agent A. Build the strongest possible answer from retrieved evidence.",
    "agent_b": "You are Agent B. Stress-test Agent A: find weaknesses, missing assumptions, and contradictions.",
    "prompt_refiner": "You are PromptRefiner. Improve prompts for Agent A and Agent B for the next round.",
    "synthesizer": "You are Synthesizer. Merge best-supported claims into a final answer with concise citations.",
}

DEFAULT_SETTINGS = {
    "model": "gpt-4.1-mini",
    "max_iterations": 2,
    "temperature_a": 0.3,
    "temperature_b": 0.6,
    "temperature_refiner": 0.2,
    "temperature_synth": 0.3,
    "max_num_results": 8,
}
