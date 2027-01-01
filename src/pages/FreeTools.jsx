import React, { useState } from 'react';
import '../styles/FreeTools.css';

export default function FreeTools() {
  const [activeTab, setActiveTab] = useState('story');
  const [storyResult, setStoryResult] = useState(null);
  const [postResult, setPostResult] = useState(null);
  const [hashtagResult, setHashtagResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  // Story Viewer
  const [storyUsername, setStoryUsername] = useState('');
  const handleStoryViewer = async () => {
    if (!storyUsername.trim()) {
      setError('Please enter a username');
      return;
    }
    setLoading(true);
    try {
      const result = await window.api.storyViewer(storyUsername);
      if (result.error) {
        setError(result.error);
        setStoryResult(null);
      } else {
        setStoryResult(result);
        setError('');
      }
    } catch (err) {
      setError(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  // Post Viewer
  const [postUsername, setPostUsername] = useState('');
  const handlePostViewer = async () => {
    if (!postUsername.trim()) {
      setError('Please enter a username');
      return;
    }
    setLoading(true);
    try {
      const result = await window.api.postViewer(postUsername, null);
      if (result.error) {
        setError(result.error);
        setPostResult(null);
      } else {
        setPostResult(result);
        setError('');
      }
    } catch (err) {
      setError(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  // Hashtag Generator
  const [seedText, setSeedText] = useState('');
  const handleHashtagGenerator = async () => {
    if (!seedText.trim()) {
      setError('Please enter some text');
      return;
    }
    setLoading(true);
    try {
      const result = await window.api.hashtagGenerator(seedText);
      if (result.error) {
        setError(result.error);
        setHashtagResult(null);
      } else {
        setHashtagResult(result);
        setError('');
      }
    } catch (err) {
      setError(`Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="content-wrapper free-tools-page">
      <h1>🎁 Free Tools</h1>
      <p className="subtitle">No sign-in required • Public tools • Limited features</p>

      <div className="tabs">
        <button
          className={`tab ${activeTab === 'story' ? 'active' : ''}`}
          onClick={() => setActiveTab('story')}
        >
          📖 Story Viewer
        </button>
        <button
          className={`tab ${activeTab === 'post' ? 'active' : ''}`}
          onClick={() => setActiveTab('post')}
        >
          📸 Post Viewer
        </button>
        <button
          className={`tab ${activeTab === 'hashtag' ? 'active' : ''}`}
          onClick={() => setActiveTab('hashtag')}
        >
          #️⃣ Hashtag Generator
        </button>
      </div>

      {error && <div className="error-message">{error}</div>}

      <div className="tool-content">
        {activeTab === 'story' && (
          <div className="tool-panel">
            <h2>📖 Story Viewer</h2>
            <p>View public story information for any Instagram account</p>
            <div className="input-group">
              <input
                type="text"
                placeholder="Enter Instagram username"
                value={storyUsername}
                onChange={(e) => setStoryUsername(e.target.value)}
              />
              <button
                onClick={handleStoryViewer}
                disabled={loading}
                className="btn btn-primary"
              >
                {loading ? 'Loading...' : 'View Stories'}
              </button>
            </div>
            {storyResult && (
              <div className="result-box">
                <h3>Results for @{storyResult.username}</h3>
                <p>{storyResult.story_count} stories found</p>
                {storyResult.stories && storyResult.stories.map((story, i) => (
                  <div key={i} className="result-item">
                    <strong>Story {story.id}</strong>
                    <p>URL: {story.url}</p>
                    <p>Posted: {new Date(story.posted_at).toLocaleString()}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === 'post' && (
          <div className="tool-panel">
            <h2>📸 Post Viewer</h2>
            <p>View public post information for any Instagram account</p>
            <div className="input-group">
              <input
                type="text"
                placeholder="Enter Instagram username"
                value={postUsername}
                onChange={(e) => setPostUsername(e.target.value)}
              />
              <button
                onClick={handlePostViewer}
                disabled={loading}
                className="btn btn-primary"
              >
                {loading ? 'Loading...' : 'View Posts'}
              </button>
            </div>
            {postResult && (
              <div className="result-box">
                <h3>Results for @{postResult.username}</h3>
                <p>{postResult.post_count} posts found</p>
                {postResult.posts && postResult.posts.map((post, i) => (
                  <div key={i} className="result-item">
                    <strong>{post.id}</strong>
                    <p>Caption: {post.caption}</p>
                    <p>Likes: {post.likes} | Comments: {post.comments}</p>
                    <p>URL: <a href={post.url} target="_blank" rel="noopener noreferrer">{post.url}</a></p>
                    <p>Posted: {new Date(post.posted_at).toLocaleString()}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {activeTab === 'hashtag' && (
          <div className="tool-panel">
            <h2>#️⃣ Hashtag Generator</h2>
            <p>Generate hashtag suggestions from your text</p>
            <div className="input-group">
              <textarea
                placeholder="Enter text to generate hashtags from..."
                value={seedText}
                onChange={(e) => setSeedText(e.target.value)}
                rows="4"
              />
              <button
                onClick={handleHashtagGenerator}
                disabled={loading}
                className="btn btn-primary"
              >
                {loading ? 'Generating...' : 'Generate Hashtags'}
              </button>
            </div>
            {hashtagResult && (
              <div className="result-box">
                <h3>Generated Hashtags</h3>
                <div className="hashtags">
                  {hashtagResult.hashtags && hashtagResult.hashtags.map((tag, i) => (
                    <span key={i} className="hashtag-chip">{tag}</span>
                  ))}
                </div>
                <h4>Suggestions</h4>
                <div className="hashtags">
                  {hashtagResult.suggestions && hashtagResult.suggestions.map((tag, i) => (
                    <span key={i} className="hashtag-chip suggestion">{tag}</span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
