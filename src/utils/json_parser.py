import json
import re
import logging

log = logging.getLogger(__name__)

def _fix_embedded_newlines(s: str) -> str:
    result = []
    in_string = False
    escape_next = False
    for ch in s:
        if escape_next:
            result.append(ch)
            escape_next = False
            continue
        if ch == "\\":
            result.append(ch)
            escape_next = True
            continue
        if ch == '"':
            in_string = not in_string
            result.append(ch)
            continue
        if in_string:
            if ch == "\n": result.append("\\n")
            elif ch == "\r": pass
            elif ch == "\t": result.append("\\t")
            else: result.append(ch)
        else:
            result.append(ch)
    return "".join(result)

def _fix_trailing_commas(s: str) -> str:
    return re.sub(r",(\s*[}\]])", r"\1", s)

def _ultra_clean_json(s: str) -> str:
    # Quitar símbolos monetarios y porcentajes en valores numéricos
    s = re.sub(r':\s*"\$(\d+\.?\d*)"', r": \1", s)
    s = re.sub(r":\s*\$(\d+\.?\d*)", r": \1", s)
    s = re.sub(r':\s*"(\d+\.?\d*)%"', r": \1", s)
    s = re.sub(r":\s*(\d+\.?\d*)%\s*([,\}])", r": \1\2", s)
    # Quitar fracciones como "8/10" y dejar solo el número
    s = re.sub(r':\s*"(\d+)/\d+"', r": \1", s)
    s = re.sub(r":\s*(\d+)/\d+\s*([,\}])", r": \1\2", s)
    # Quitar comas de miles en números
    def remove_commas_from_numbers(match):
        value = match.group(1).replace(",", "")
        suffix = match.group(2)
        return f": {value}{suffix}"
    s = re.sub(r":\s*([\d,]+,[\d,]*\.?\d*)\s*([,\}])", remove_commas_from_numbers, s)
    return s

def _sanitize_llm_json(s: str) -> str:
    """Escapa valores que no son JSON válidos pero que el LLM puso sin comillas."""
    def _is_valid_json_value(v: str) -> bool:
        v = v.strip()
        if not v: return True
        if v[0] in ('"', "{", "["): return True
        if v.lower() in ("true", "false", "null"): return True
        # Intentar ver si es un número después de limpiar
        v_clean = v.replace("$", "").replace("%", "").replace(",", "")
        try:
            float(v_clean)
            return True
        except ValueError: return False

    fixed = []
    _KV = re.compile(r'^(\s*"(?:[^"\\]|\\.)*"\s*:\s*)(.+?)(,?\s*)$')
    for line in s.split("\n"):
        m = _KV.match(line)
        if m:
            prefix, raw_val, suffix = m.group(1), m.group(2), m.group(3)
            if not _is_valid_json_value(raw_val):
                escaped = raw_val.strip().replace("\\", "\\\\").replace('"', '\\"')
                line = f'{prefix}"{escaped}"{suffix}'
        fixed.append(line)
    return "\n".join(fixed)

def extract_json_block(raw: str) -> str | None:
    if not raw: return None
    
    # Buscar bloques de código markdown
    if "```json" in raw:
        s = raw.find("```json") + len("```json")
        e = raw.find("```", s)
        if e != -1: return raw[s:e].strip()
    elif "```" in raw:
        s = raw.find("```") + 3
        e = raw.find("```", s)
        if e != -1:
            # Si el bloque empieza con un lenguaje (ej: ```python), saltar la primera línea
            content = raw[s:e].strip()
            if "\n" in content and not content.startswith("{"):
                content = content[content.find("\n")+1:].strip()
            return content

    # Buscar por llaves balanceadas
    start = raw.find("{")
    if start == -1: return None
    
    brace_level = 0
    in_string = False
    escape_next = False
    for i in range(start, len(raw)):
        ch = raw[i]
        if escape_next:
            escape_next = False
            continue
        if ch == "\\":
            escape_next = True
            continue
        if ch == '"':
            in_string = not in_string
        if not in_string:
            if ch == "{":
                brace_level += 1
            elif ch == "}":
                brace_level -= 1
                if brace_level == 0:
                    return raw[start : i + 1]
    
    # Fallback al último cierre de llave
    last = raw.rfind("}")
    if last > start:
        return raw[start : last + 1]
    return None

def parse_json(raw: str) -> dict | None:
    if not raw: return None
    raw = raw.strip()
    
    block = extract_json_block(raw)
    if not block: return None
    
    # Intentar varias técnicas de limpieza
    candidates = [
        block,
        _fix_trailing_commas(block),
        _fix_embedded_newlines(block),
        _fix_trailing_commas(_fix_embedded_newlines(block)),
        _ultra_clean_json(block),
        _sanitize_llm_json(block),
        _sanitize_llm_json(_fix_trailing_commas(_fix_embedded_newlines(_ultra_clean_json(block))))
    ]
    
    # Intentar cerrar llaves si faltan
    open_c = block.count("{")
    close_c = block.count("}")
    if open_c > close_c:
        closed = block + "}" * (open_c - close_c)
        candidates.append(closed)
        candidates.append(_fix_trailing_commas(closed))

    for c in candidates:
        try:
            return json.loads(c)
        except json.JSONDecodeError:
            continue
            
    log.warning(f"JSON parse failed. Raw length: {len(raw)}.")
    return None
