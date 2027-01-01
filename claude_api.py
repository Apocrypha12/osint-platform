"""One place for requests to Claude."""
import anthropic

MODEL = "claude-opus-5-6"


def ask(prompt: str, schema: dict | None = None) -> str:
    """Return Claude's answer as text, or as JSON text when a schema is given."""
    output_config = {"effort": "low"}
    if schema:
        output_config["format"] = {"type": "json_schema", "schema": schema}
    try:
        response = anthropic.Anthropic().beta.messages.create(
            model=MODEL,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config=output_config,
            messages=[{"role": "user", "content": prompt}],
        )
    except anthropic.AuthenticationError:
        raise ValueError("Claude rejected the API key. Check ANTHROPIC_API_KEY in the .env file.")
    except anthropic.APIStatusError as error:
        raise ValueError(f"Claude could not answer: {error.message}")
    except anthropic.APIConnectionError:
        raise ValueError("Could not reach Claude. Check the internet connection.")
    except (TypeError, anthropic.AnthropicError) as error:
        if "auth" not in str(error).lower() and "credential" not in str(error).lower():
            raise
        raise ValueError("Claude is not set up yet. Add ANTHROPIC_API_KEY to the .env file.")
    if response.stop_reason != "end_turn":
        raise ValueError(f"Claude did not finish the answer ({response.stop_reason}).")
    return "".join(block.text for block in response.content if block.type == "text")
