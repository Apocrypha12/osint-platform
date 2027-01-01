"""Text analysis: word frequencies, wordclouds over target corpus."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from db import connect


COMMON_WORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "up", "about", "into", "through", "during",
    "i", "you", "he", "she", "it", "we", "they", "what", "which", "who",
    "is", "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "do", "does", "did", "will", "would", "could", "should", "may", "might",
    "that", "this", "these", "those", "can", "me", "him", "her", "us", "them",
    "my", "your", "his", "her", "its", "our", "their", "if", "as", "just",
    "so", "than", "then", "because", "while", "where", "when", "how", "why",
    "all", "each", "every", "both", "few", "more", "most", "other", "some",
    "such", "no", "nor", "not", "only", "own", "same", "so", "too", "very",
    "it", "its", "they", "them", "theirs", "what", "which", "who", "whom",
    "dont", "doesnt", "didnt", "wont", "wouldnt", "couldnt", "shouldnt",
}


def extract_text_corpus(db_path: Path, target_id: int) -> str:
    """Extract all text (posts + comments) for a target."""
    conn = connect(db_path)
    try:
        # Posts captions
        posts = conn.execute(
            "SELECT caption FROM posts WHERE target_id=? AND caption IS NOT NULL",
            (target_id,),
        ).fetchall()

        # Posts selftext (Reddit)
        posts_text = conn.execute(
            "SELECT raw FROM posts WHERE target_id=? AND raw IS NOT NULL",
            (target_id,),
        ).fetchall()

        # Comments
        comments = conn.execute(
            "SELECT text FROM comments "
            "WHERE post_id IN (SELECT post_id FROM posts WHERE target_id=?) "
            "AND text IS NOT NULL",
            (target_id,),
        ).fetchall()

        # Profile bio
        profile = conn.execute(
            "SELECT bio FROM targets WHERE id=? AND bio IS NOT NULL",
            (target_id,),
        ).fetchone()

        corpus = []
        corpus.extend([p["caption"] for p in posts])
        corpus.extend([p["raw"] for p in posts_text if isinstance(p["raw"], str)])
        corpus.extend([c["text"] for c in comments])
        if profile and profile["bio"]:
            corpus.append(profile["bio"])

        return " ".join(corpus).lower()
    finally:
        conn.close()


def analyze_word_frequencies(text: str, top_n: int = 50) -> list[dict]:
    """Analyze word frequencies, filtering common words."""
    words = text.split()
    words = [w for w in words if len(w) > 3 and w not in COMMON_WORDS]
    counts = Counter(words)
    return [
        {"word": word, "count": count}
        for word, count in counts.most_common(top_n)
    ]


def generate_wordcloud(db_path: Path, target_id: int, output_path: Path) -> None:
    """Generate wordcloud image from target corpus."""
    try:
        from wordcloud import WordCloud
    except ImportError:
        raise ImportError("wordcloud not installed: pip install wordcloud")

    text = extract_text_corpus(db_path, target_id)
    if not text:
        return

    # Generate wordcloud
    wc = WordCloud(
        width=1200,
        height=600,
        background_color="white",
        stopwords=COMMON_WORDS,
        relative_scaling=0.5,
        min_font_size=10,
    ).generate(text)

    # Save
    wc.to_file(str(output_path))


def detect_interests(db_path: Path, target_id: int) -> list[str]:
    """Infer target's interests from top words (keywords above corpus average)."""
    text = extract_text_corpus(db_path, target_id)
    freqs = analyze_word_frequencies(text, top_n=100)

    if not freqs:
        return []

    # Average frequency
    avg = sum(f["count"] for f in freqs) / len(freqs)

    # Keywords above average
    keywords = [f["word"] for f in freqs if f["count"] > avg]
    return keywords[:20]  # Top 20


def linguistic_profile(db_path: Path, target_id: int) -> dict:
    """Compute linguistic signals: vocabulary size, avg word length, etc."""
    text = extract_text_corpus(db_path, target_id)
    words = [w for w in text.split() if len(w) > 1]

    if not words:
        return {}

    unique_words = len(set(words))
    avg_word_len = sum(len(w) for w in words) / len(words)
    vocab_richness = unique_words / len(words) if words else 0

    return {
        "total_words": len(words),
        "unique_words": unique_words,
        "avg_word_length": round(avg_word_len, 1),
        "vocabulary_richness": round(vocab_richness, 2),  # type-token ratio
    }
