import React, { useState, useEffect, useRef } from 'react';
import { useParams } from 'react-router-dom';
import PostGrid from './PostGrid';
import '../styles/Profile.css';

function Profile() {
  const { id } = useParams();
  const [profile, setProfile] = useState(null);
  const [openUrl, setOpenUrl] = useState(null);
  const liveView = useRef(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchProfile();
  }, [id]);

  const fetchProfile = async () => {
    try {
      if (id) {
        const profileData = await window.api.getProfile(id);
        setProfile(profileData);
      }
      setLoading(false);
    } catch (error) {
      console.error('Error fetching profile:', error);
      setLoading(false);
    }
  };

  const openPost = (url) => {
    setOpenUrl(url);
    liveView.current.scrollIntoView({ behavior: 'smooth' });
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

      {profile.platform === 'instagram' && (
        <>
          <PostGrid targetId={Number(id)} onOpen={openPost} />
          <div ref={liveView}>
            {openUrl && (
              <button className="btn btn-primary live-back" onClick={() => setOpenUrl(null)}>
                Back to full profile
              </button>
            )}
            <webview
              className="instagram-view"
              src={openUrl || `https://www.instagram.com/${encodeURIComponent(profile.username)}/`}
              partition="persist:instagram"
            />
          </div>
        </>
      )}
    </div>
  );
}

export default Profile;
