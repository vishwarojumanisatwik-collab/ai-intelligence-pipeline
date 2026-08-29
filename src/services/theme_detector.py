import re


THEME_PATTERNS = {
    "LLM": [
        r"\bllms?\b",
        r"\blarge[\s-]+language[\s-]+models?\b",
        r"\blanguage[\s-]+models?\b",
    ],

    "AI Agents": [
        r"\bagentic\b",
        r"\bagents?\b",
        r"\bmulti[\s-]+agents?\b",
        r"\bautonomous[\s-]+agents?\b",
        r"\bllm[\s-]+agents?\b",
    ],

    "RAG": [
        r"\brag\b",
        r"\bretrieval[\s-]+augmented[\s-]+generation\b",
        r"\bretrieval[\s-]+augmented\b",
    ],

    "Reinforcement Learning": [
        r"\breinforcement[\s-]+learning\b",
        r"\bpolicy[\s-]+optimization\b",
        r"\breward[\s-]+(?:model|signal|optimization|learning)\b",
        r"\bpolicy[\s-]+gradient\b",
        r"\bactor[\s-]+critic\b",
        r"\bproximal[\s-]+policy[\s-]+optimization\b",
    ],

    "Reasoning": [
        r"\breasoning\b",
        r"\bchain[\s-]+of[\s-]+thought\b",
        r"\blogical[\s-]+reasoning\b",
        r"\bmathematical[\s-]+reasoning\b",
        r"\bcomplex[\s-]+reasoning\b",
        r"\btest[\s-]+time[\s-]+scaling\b",
    ],

    "Evaluation & Benchmarking": [
        r"\bbenchmark(?:ing)?\b",
        r"\bevaluat(?:e|es|ed|ing|ion)\b",
        r"\bevaluation[\s-]+framework\b",
        r"\bperformance[\s-]+evaluation\b",
        r"\bempirical[\s-]+evaluation\b",
    ],

    "Computer Vision": [
        r"\bcomputer[\s-]+vision\b",
        r"\bvisual\b",
        r"\bimages?\b",
        r"\bvideos?\b",
        r"\bvision[\s-]+language\b",
        r"\bvisual[\s-]+language\b",
        r"\bobject[\s-]+detection\b",
        r"\bimage[\s-]+recognition\b",
    ],

    "Model Efficiency": [
        r"\befficient\b",
        r"\befficiency\b",
        r"\bpruning\b",
        r"\bcompression\b",
        r"\bquantization\b",
        r"\binference\b",
        r"\bparameter[\s-]+efficient\b",
        r"\btest[\s-]+time[\s-]+efficiency\b",
        r"\bmodel[\s-]+compression\b",
    ],

    "Multimodal": [
        r"\bmultimodal\b",
        r"\bvision[\s-]+language\b",
        r"\bvisual[\s-]+language\b",
        r"\baudio\b",
        r"\bspeech\b",
        r"\btext[\s-]+to[\s-]+image\b",
        r"\bimage[\s-]+text\b",
    ],

    "Knowledge": [
        r"\bknowledge\b",
        r"\bknowledge[\s-]+editing\b",
        r"\bknowledge[\s-]+graph\b",
        r"\bknowledge[\s-]+base\b",
        r"\bworld[\s-]+knowledge\b",
    ],

    "Memory": [
        r"\bmemory\b",
        r"\blong[\s-]+term[\s-]+memory\b",
        r"\bworking[\s-]+memory\b",
        r"\bepisodic[\s-]+memory\b",
        r"\bmemory[\s-]+governance\b",
    ],

    "Security & Safety": [
        r"\bsecurity\b",
        r"\bsafety\b",
        r"\bprompt[\s-]+injection\b",
        r"\bpoisoning\b",
        r"\battack(?:s)?\b",
        r"\balignment\b",
        r"\bcybersecurity\b",
        r"\badversarial\b",
        r"\btrustworthy\b",
    ],

    "Robotics": [
        r"\brobot(?:s|ics)?\b",
        r"\bautonomous[\s-]+driving\b",
        r"\brobotic[\s-]+system\b",
        r"\bmanipulation\b",
        r"\bembodied[\s-]+agent\b",
    ],
}


COMPILED_PATTERNS = {
    theme: [re.compile(pattern, re.IGNORECASE) for pattern in patterns]
    for theme, patterns in THEME_PATTERNS.items()
}


def detect_themes(text):
    """
    Detect research themes using shared regex patterns.
    A theme is assigned once if any of its patterns matches.
    """
    if not text:
        return []

    return [
        theme
        for theme, patterns in COMPILED_PATTERNS.items()
        if any(pattern.search(text) for pattern in patterns)
    ]
