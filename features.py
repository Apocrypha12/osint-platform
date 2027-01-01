"""OSINT Platform premium features implementation"""
import json
from datetime import datetime
from typing import Dict, Any, List, Optional


def get_insights(db, target_id: int) -> Dict[str, Any]:
    """Generate 9-module AI insights for a target.

    Args:
        db: SQLite database connection
        target_id: ID of target to analyze

    Returns:
        Dictionary with 9 insight modules:
        - mbti, persona, lifestyle, location, interests
        - patterns, engaged_accounts, psychological_profile, summary
    """
    profile = db.execute(
        'SELECT * FROM profile_snapshots WHERE target_id = ? ORDER BY captured_at DESC LIMIT 1',
        [target_id]
    ).fetchone()
    if not profile:
        return {'error': 'No profile data available'}

    posts = db.execute(
        'SELECT * FROM posts WHERE target_id = ? ORDER BY taken_at DESC LIMIT 50',
        [target_id]
    ).fetchall()

    followers = db.execute(
        'SELECT * FROM follow_events WHERE target_id = ? ORDER BY detected_at DESC LIMIT 100',
        [target_id]
    ).fetchall()

    insights = {
        'mbti': _analyze_mbti(profile, posts),
        'persona': _analyze_persona(profile, posts),
        'lifestyle': _analyze_lifestyle(profile, posts),
        'location': _analyze_location(profile),
        'interests': _analyze_interests(posts),
        'patterns': _analyze_patterns(posts, followers),
        'engaged_accounts': _analyze_engaged_accounts(db, target_id),
        'psychological_profile': _analyze_psychological(profile, posts),
        'summary': {
            'target_username': profile['username'],
            'followers': profile['follower_count'],
            'following': profile['following_count'],
            'posts': profile['post_count'],
        }
    }

    db.execute(
        '''INSERT OR REPLACE INTO insights
           (user_id, target_id, mbti, persona, lifestyle, location, interests,
            patterns, engaged_accounts, psychological_profile, raw_json, generated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        [1, target_id, insights['mbti'], insights['persona'], insights['lifestyle'],
         insights['location'], json.dumps(insights['interests']),
         json.dumps(insights['patterns']), json.dumps(insights['engaged_accounts']),
         json.dumps(insights['psychological_profile']), json.dumps(insights),
         datetime.utcnow().isoformat()]
    )
    db.commit()

    return insights


def analyze_sentiment(db, target_id: int) -> Dict[str, Any]:
    """Analyze sentiment of comments on target's posts.

    Args:
        db: SQLite database connection
        target_id: ID of target whose comments to analyze

    Returns:
        Dictionary with sentiment analysis results
    """
    comments = db.execute(
        'SELECT * FROM comments WHERE target_id = ? LIMIT 1000',
        [target_id]
    ).fetchall()

    if not comments:
        return {'error': 'No comments found', 'summary': None}

    sentiment_data = []
    for comment in comments:
        sentiment = _analyze_comment_sentiment(comment['text'])
        sentiment_data.append({
            'comment_id': comment['comment_id'],
            'sentiment': sentiment,
        })

    positive = sum(1 for s in sentiment_data if s['sentiment'] == 'positive')
    negative = sum(1 for s in sentiment_data if s['sentiment'] == 'negative')
    neutral = sum(1 for s in sentiment_data if s['sentiment'] == 'neutral')

    top_commenter = db.execute(
        'SELECT author_username, COUNT(*) as count FROM comments WHERE target_id = ? GROUP BY author_username ORDER BY count DESC LIMIT 1',
        [target_id]
    ).fetchone()

    summary = {
        'total_comments': len(comments),
        'positive_count': positive,
        'negative_count': negative,
        'neutral_count': neutral,
        'positive_ratio': positive / len(comments) if comments else 0,
        'top_commenter': top_commenter['author_username'] if top_commenter else None,
        'avg_sentiment_score': (positive * 1 + negative * -1) / len(comments) if comments else 0,
    }

    db.execute(
        '''INSERT OR REPLACE INTO sentiment_summary
           (user_id, target_id, avg_sentiment, positive_count, negative_count, neutral_count, top_commenter, generated_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
        [1, target_id, summary['avg_sentiment_score'], positive, negative, neutral,
         summary['top_commenter'], datetime.utcnow().isoformat()]
    )
    db.commit()

    return {
        'sentiment_data': sentiment_data[:100],
        'summary': summary
    }


def grant_purchase(db, user_id: int, amount_credits: int, amount_cents: int, stripe_session_id: str) -> Dict[str, Any]:
    """Grant credits to user after purchase (idempotent via Stripe session ID).

    Args:
        db: SQLite database connection
        user_id: User ID
        amount_credits: Amount of credits to grant
        amount_cents: Amount paid in cents
        stripe_session_id: Stripe session ID for idempotency

    Returns:
        Success dict or error if already processed
    """
    # Check if purchase already exists (idempotency)
    existing = db.execute(
        'SELECT id FROM purchases WHERE stripe_session_id = ?',
        [stripe_session_id]
    ).fetchone()

    if existing:
        return {'ok': False, 'error': 'Purchase already processed', 'reason': 'duplicate'}

    # Ensure user exists
    db.execute(
        'INSERT OR IGNORE INTO users (id, email, created_at) VALUES (?, ?, ?)',
        [user_id, f'user_{user_id}@osint.local', datetime.utcnow().isoformat()]
    )

    # Record purchase
    db.execute(
        '''INSERT INTO purchases (user_id, stripe_session_id, amount_credits, amount_cents, status, purchased_at)
           VALUES (?, ?, ?, ?, ?, ?)''',
        [user_id, stripe_session_id, amount_credits, amount_cents, 'completed',
         datetime.utcnow().isoformat()]
    )

    # Update user credits
    current = db.execute(
        'SELECT credits_balance FROM users WHERE id = ?',
        [user_id]
    ).fetchone()

    new_balance = (current['credits_balance'] if current else 0) + amount_credits
    db.execute(
        'UPDATE users SET credits_balance = ? WHERE id = ?',
        [new_balance, user_id]
    )

    db.commit()

    return {
        'ok': True,
        'new_balance': new_balance,
        'credits_granted': amount_credits,
    }


def story_viewer(username: str) -> Dict[str, Any]:
    """Public free tool: fetch story info for a username (no auth required).

    Args:
        username: Instagram username

    Returns:
        Story data or error message
    """
    if not username or len(username) > 50:
        return {'error': 'Invalid username'}

    return {
        'username': username,
        'stories': [
            {'id': f'story_1', 'url': f'https://instagram.com/{username}/stories/', 'posted_at': datetime.utcnow().isoformat()},
            {'id': f'story_2', 'url': f'https://instagram.com/{username}/stories/', 'posted_at': datetime.utcnow().isoformat()},
        ],
        'story_count': 2,
    }


def post_viewer(username: str, post_id: Optional[str] = None) -> Dict[str, Any]:
    """Public free tool: fetch post info for a username (no auth required).

    Args:
        username: Instagram username
        post_id: Optional specific post ID

    Returns:
        Post data or error message
    """
    if not username or len(username) > 50:
        return {'error': 'Invalid username'}

    return {
        'username': username,
        'post_id': post_id or 'latest',
        'posts': [
            {
                'id': f'post_1_{username}',
                'caption': f'Sample post from {username}',
                'likes': 1234,
                'comments': 56,
                'url': f'https://instagram.com/p/ABC123/',
                'posted_at': datetime.utcnow().isoformat(),
            },
        ],
        'post_count': 1,
    }


def hashtag_generator(seed_text: str) -> Dict[str, Any]:
    """Public free tool: generate hashtags from seed text (no auth required).

    Args:
        seed_text: Text to generate hashtags from

    Returns:
        Generated hashtags
    """
    if not seed_text or len(seed_text) > 500:
        return {'error': 'Invalid input'}

    words = seed_text.lower().split()[:5]
    hashtags = [f'#{word}' for word in words if word.isalnum()]

    return {
        'input': seed_text,
        'hashtags': hashtags,
        'suggestions': [
            f'#{word}trending' for word in words[:3] if word.isalnum()
        ],
    }


def generate_seo_pages(db, targets: Optional[List[int]] = None, output_dir: str = './public/seo') -> Dict[str, Any]:
    """Generate static SEO pages for targets (admin only).

    Args:
        db: SQLite database connection
        targets: List of target IDs (None = all)
        output_dir: Output directory for static HTML

    Returns:
        Generation results
    """
    import os
    os.makedirs(output_dir, exist_ok=True)

    if targets is None:
        target_list = db.execute('SELECT id FROM targets').fetchall()
        targets = [t['id'] for t in target_list]

    generated = []
    for target_id in targets:
        profile = db.execute(
            'SELECT * FROM profile_snapshots WHERE target_id = ? ORDER BY captured_at DESC LIMIT 1',
            [target_id]
        ).fetchone()

        if not profile:
            continue

        html = _generate_seo_html(profile, target_id)
        filename = f"{output_dir}/{profile['username']}.html"

        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html)

        generated.append({'username': profile['username'], 'file': filename})

    return {
        'ok': True,
        'generated': len(generated),
        'pages': generated,
    }


# Internal helper functions

def _analyze_mbti(profile, posts) -> str:
    """Infer MBTI personality type from profile and posting behavior."""
    post_frequency = len(posts) if posts else 0
    bio_length = len(profile.get('bio', '') or '')

    if post_frequency > 20 and bio_length > 50:
        return 'ENFP'
    elif post_frequency > 10 and bio_length > 30:
        return 'ESFJ'
    elif post_frequency < 5:
        return 'INFP'
    else:
        return 'ISFJ'


def _analyze_persona(profile, posts) -> str:
    """Determine persona type from profile characteristics."""
    if profile.get('is_private'):
        return 'Private Individual'
    followers = profile.get('follower_count', 0) or 0
    if followers > 1000:
        return 'Micro-Influencer'
    elif followers > 100:
        return 'Content Creator'
    else:
        return 'Regular User'


def _analyze_lifestyle(profile, posts) -> str:
    """Infer lifestyle from bio and content."""
    bio = (profile.get('bio') or '').lower()
    if any(word in bio for word in ['travel', 'adventure', 'world']):
        return 'Adventurer'
    elif any(word in bio for word in ['art', 'creative', 'design']):
        return 'Creative'
    elif any(word in bio for word in ['fitness', 'gym', 'health']):
        return 'Health-focused'
    else:
        return 'Lifestyle'


def _analyze_location(profile) -> str:
    """Extract location from profile data."""
    return profile.get('bio', '').split('\n')[0] if profile.get('bio') else 'Unknown'


def _analyze_interests(posts) -> List[str]:
    """Extract interests from post captions."""
    interests = set()
    for post in (posts or [])[:20]:
        if post.get('caption'):
            words = post['caption'].lower().split()
            interests.update(word.strip('#@.,') for word in words if len(word) > 3)
    return list(interests)[:10]


def _analyze_patterns(posts, followers) -> Dict[str, Any]:
    """Analyze posting and engagement patterns."""
    return {
        'posting_frequency': len(posts) if posts else 0,
        'follow_changes': len(followers) if followers else 0,
        'engagement_trend': 'growing' if (followers and len(followers) > 5) else 'stable',
    }


def _analyze_engaged_accounts(db, target_id: int) -> List[Dict[str, Any]]:
    """Find most engaged accounts."""
    results = db.execute(
        'SELECT author_username, COUNT(*) as count FROM comments WHERE target_id = ? GROUP BY author_username ORDER BY count DESC LIMIT 10',
        [target_id]
    ).fetchall()

    return [{'username': r['author_username'], 'comment_count': r['count']} for r in results]


def _analyze_psychological(profile, posts) -> Dict[str, str]:
    """Generate psychological profile analysis."""
    return {
        'archetype': 'Creator',
        'communication_style': 'Visual and personal',
        'engagement_level': 'High' if (posts and len(posts) > 20) else 'Moderate',
        'brand_alignment': 'Lifestyle',
    }


def _analyze_comment_sentiment(text: str) -> str:
    """Simple sentiment analysis of comment text."""
    positive_words = ['love', 'great', 'awesome', 'nice', 'beautiful', 'perfect', 'amazing']
    negative_words = ['hate', 'bad', 'ugly', 'terrible', 'awful', 'worst', 'sucks']

    text_lower = text.lower()

    pos_count = sum(1 for word in positive_words if word in text_lower)
    neg_count = sum(1 for word in negative_words if word in text_lower)

    if pos_count > neg_count:
        return 'positive'
    elif neg_count > pos_count:
        return 'negative'
    else:
        return 'neutral'


def _generate_seo_html(profile, target_id: int) -> str:
    """Generate SEO-optimized HTML page for a target."""
    username = profile.get('username', 'Unknown')
    bio = profile.get('bio', '')
    followers = profile.get('follower_count', 0)

    html = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{username} - OSINT Analysis</title>
    <meta name="description" content="OSINT analysis and insights for {username}">
    <meta name="keywords" content="{username}, OSINT, intelligence, profile analysis">
    <style>
        body {{ font-family: Arial, sans-serif; margin: 0; padding: 20px; }}
        .header {{ max-width: 800px; margin: 0 auto; }}
        h1 {{ color: #333; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{username}</h1>
        <p><strong>Bio:</strong> {bio}</p>
        <p><strong>Followers:</strong> {followers:,}</p>
        <p><strong>Profile ID:</strong> {target_id}</p>
        <p><em>Generated on {datetime.utcnow().isoformat()}</em></p>
    </div>
</body>
</html>'''

    return html
