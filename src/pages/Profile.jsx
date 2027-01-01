import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import '../styles/Profile.css';

function Profile() {
  const { id } = useParams();
  const [profile, setProfile] = useState(null);
  const [posts, setPosts] = useState([]);
  const [followers, setFollowers] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchProfile();
  }, [id]);

  const fetchProfile = async () => {
    try {
      if (id) {
        const profileData = await window.api.getProfile(id);
        setProfile(profileData);

        const postsData = await window.api.getPosts(id, 10);
        setPosts(postsData);

        const followersData = await window.api.getFollowers(id, 10);
        setFollowers(followersData);
      }
      setLoading(false);
    } catch (error) {
      console.error('Error fetching profile:', error);
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="profile loading">Loading profile...</div>;
  }

  if (!profile) {
    return <div className="profile empty">Profile not found</div>;
  }

  return (
    <div className="profile">
      <div className="profile-header">
        <div className="profile-info">
          <h2>{profile.display_name || profile.username}</h2>
          <p className="username">@{profile.username}</p>
          <p className="bio">{profile.bio}</p>
        </div>
        <div className="profile-stats">
          <div className="stat">
            <span className="label">Followers</span>
            <span className="value">{profile.follower_count ?? '—'}</span>
          </div>
          <div className="stat">
            <span className="label">Following</span>
            <span className="value">{profile.following_count ?? '—'}</span>
          </div>
          <div className="stat">
            <span className="label">Posts</span>
            <span className="value">{profile.post_count ?? '—'}</span>
          </div>
        </div>
      </div>

      {profile.platform === 'instagram' ? (
        <webview
          className="instagram-view"
          src={`https://www.instagram.com/${encodeURIComponent(profile.username)}/`}
          partition="persist:instagram"
        />
      ) : (
        <div className="profile-content">
          <div className="section">
            <h3>Recent Posts</h3>
            {posts.length === 0 ? (
              <p className="empty">No posts found</p>
            ) : (
              <div className="posts-grid">
                {posts.map((post) => (
                  <div key={post.id} className="post-card">
                    <p className="caption">{post.caption}</p>
                    <small className="date">{new Date(post.taken_at).toLocaleDateString()}</small>
                    <div className="engagement">
                      <span>❤️ {post.like_count || 0}</span>
                      <span>💬 {post.comment_count || 0}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="section">
            <h3>Followers Sample</h3>
            {followers.length === 0 ? (
              <p className="empty">No followers data</p>
            ) : (
              <div className="followers-list">
                {followers.map((follower) => (
                  <div key={follower.id} className="follower-item">
                    <span className="name">{follower.display_name || follower.username}</span>
                    <span className="username">@{follower.username}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default Profile;
