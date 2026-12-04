def estimate_tokens(text):
    if not text:
        return 0
    return max(1, len(text) // 4)

def count_tokens(text):
    return estimate_tokens(text)

def truncate_text(text, max_tokens):
    if not text or max_tokens <= 0:
        return ""

    max_characters = max_tokens * 4

    if len(text) <= max_characters:
        return text
    return text[:max_characters].rsplit(" ", 1)[0]

def manage_context(sources, max_tokens):
    selected_sources = []
    remaining_tokens = max_tokens

    for source in sources:
        content = source.get("content", source.get("page_content", ""))

        required_tokens = estimate_tokens(content)

        if required_tokens <= remaining_tokens:
            selected_sources.append(source.copy())
            remaining_tokens -= required_tokens

        elif remaining_tokens > 0:
            selected_source = source.copy()
            selected_source["content"] = truncate_text( content, remaining_tokens)
            selected_sources.append(selected_source)
            break
        else:
            break
    return selected_sources