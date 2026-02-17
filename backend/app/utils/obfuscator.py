"""
JavaScript Obfuscator
Heavy obfuscation for production code
"""
import random
import string
import base64


def generate_random_name(length=8):
    """Generate random variable name"""
    return ''.join(random.choices(string.ascii_lowercase, k=length))


def obfuscate_strings(code: str) -> str:
    """
    Obfuscate all string literals
    Converts "text" to atob("base64")
    """
    import re
    
    def encode_string(match):
        text = match.group(1)
        encoded = base64.b64encode(text.encode()).decode()
        return f'atob("{encoded}")'
    
    # Replace string literals
    code = re.sub(r'"([^"]+)"', encode_string, code)
    code = re.sub(r"'([^']+)'", encode_string, code)
    
    return code


def add_dead_code(code: str) -> str:
    """Add random dead code to confuse analysis"""
    dead_code_snippets = [
        f"var {generate_random_name()}=Math.random()*999;",
        f"if(false){{{generate_random_name()}()}}",
        f"var {generate_random_name()}=[1,2,3].map(x=>x*2);",
        f"console.log.bind(console,{generate_random_name()});",
    ]
    
    # Insert random dead code
    lines = code.split('\n')
    for _ in range(5):
        pos = random.randint(0, len(lines))
        lines.insert(pos, random.choice(dead_code_snippets))
    
    return '\n'.join(lines)


def minify(code: str) -> str:
    """Remove whitespace and comments"""
    import re
    
    # Remove comments
    code = re.sub(r'//.*?\n', '\n', code)
    code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
    
    # Remove extra whitespace
    code = re.sub(r'\s+', ' ', code)
    code = re.sub(r';\s*', ';', code)
    code = re.sub(r',\s*', ',', code)
    code = re.sub(r'{\s*', '{', code)
    code = re.sub(r'\s*}', '}', code)
    
    return code.strip()


def full_obfuscate(code: str) -> str:
    """
    Apply full obfuscation pipeline
    
    WARNING: This makes code nearly unreadable
    """
    # Step 1: Obfuscate strings
    code = obfuscate_strings(code)
    
    # Step 2: Add dead code
    code = add_dead_code(code)
    
    # Step 3: Minify
    code = minify(code)
    
    # Step 4: Wrap in IIFE
    code = f"(function(){{" + code + "}})();"
    
    return code
