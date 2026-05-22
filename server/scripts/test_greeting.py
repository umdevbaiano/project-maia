import re

def _is_greeting(message: str) -> bool:
    """Check if the message is a simple greeting or smalltalk to short-circuit RAG retrieval."""
    msg = message.strip().lower()
    
    # Ignore empty or punctuation-only messages
    if not msg or re.match(r'^[\s?!.,;:\-_]+$', msg):
        return True
        
    # Remove common punctuation for greeting classification (e.g. "olá, tudo bem?" -> "olá tudo bem")
    msg_clean = re.sub(r'[,;.!\-_?]', ' ', msg)
    msg_clean = re.sub(r'\s+', ' ', msg_clean).strip()
    
    # If the normalized message is longer than 60 characters, it is likely not a simple greeting/small talk
    if len(msg_clean) > 60:
        return False
        
    # Common conversational / greeting patterns in Portuguese & English
    greetings_patterns = [
        r'^(oi|ol[aá]|bom\s+dia|boa\s+tarde|boa\s+noite)$',
        r'^(como\s+vai|tudo\s+bem|tudo\s+bom|e\s+a[ií])$',
        r'^(est[aá]\s+tudo\s+bem\s+por\s+a[ií])$',
        r'^(ol[aá]\s+como\s+vai)$',
        r'^(oi\s+tudo\s+bem)$',
        r'^(quem\s+[eé]\s+voc?[eê])$',
        r'^(o\s+que\s+voc?[eê]\s+faz)$',
        r'^(ajuda)$',
        r'^help$',
        r'^hello$',
        r'^hi$'
    ]
    
    # Check if the message matches any of the patterns
    for pattern in greetings_patterns:
        if re.search(pattern, msg_clean):
            return True
            
    return False

# Test cases: (message, expected_result)
test_cases = [
    ("Olá", True),
    ("olá", True),
    ("Oi", True),
    ("oi", True),
    ("bom dia", True),
    ("boa tarde", True),
    ("boa noite", True),
    ("como vai", True),
    ("tudo bem", True),
    ("está tudo bem por aí?", True),
    ("esta tudo bem por ai", True),
    ("quem é você?", True),
    ("o que você faz?", True),
    ("olá, como vai?", True),
    ("oi tudo bem", True),
    ("ajuda", True),
    ("hello", True),
    ("hi", True),
    ("Estou com dúvida sobre a petição inicial de um caso de alimentos", False),
    ("quais são as leis de trânsito brasileiras aplicáveis a colisão?", False),
    ("me ajude a elaborar uma petição de divórcio consensual", False),
    ("!!!", True),
    ("", True)
]

print("Running test cases for _is_greeting...")
success = True
for message, expected in test_cases:
    result = _is_greeting(message)
    if result != expected:
        print(f"❌ Failed: '{message}' | Expected: {expected} | Got: {result}")
        success = False
    else:
        print(f"✅ Passed: '{message}' -> {result}")

if success:
    print("\n🎉 All greeting tests passed successfully!")
else:
    print("\n❌ Some tests failed.")
