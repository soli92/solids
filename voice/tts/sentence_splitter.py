"""voice/tts/sentence_splitter.py — split text into sentences for progressive synthesis.

No external dependencies: stdlib only.
"""

import re


def split_into_sentences(text: str) -> list[str]:
    """Split text into sentences for progressive synthesis (reduced latency).

    Splits on sentence end ('.', '!', '?') followed by whitespace, or on
    a double newline ('\\n\\n' or more).  Removes empty sentences after trimming
    leading/trailing whitespace.

    Useful to synthesize and play one sentence at a time:
        for sentence in split_into_sentences(full_text):
            audio = await asyncio.to_thread(tts.synthesize, sentence)
            playback.play(audio)

    Args:
        text: Raw text to split.

    Returns:
        List of non-empty sentences, each stripped of leading/trailing whitespace.
    """
    # Split on sentence end (.!?) followed by whitespace, or on a double newline
    parts = re.split(r'(?<=[.!?])\s+|\n{2,}', text.strip())
    return [s.strip() for s in parts if s.strip()]
