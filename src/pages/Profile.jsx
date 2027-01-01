import React, { useState, useEffect, useRef } from 'react';
import { useParams } from 'react-router-dom';
import LiveView from './LiveView';
import PostGrid from './PostGrid';
import '../styles/Profile.css';

function Profile() {
  const { id } = useParams();
  const [profile, setProfile] = useState(null);
  const [openUrl, setOpenUrl] = useState(null);
  const [openCount, setOpenCount] = useState(0);
  const liveView = useRef(null);
  const [downloading, setDownloading] = useState(false);
  const [downloadResult, setDownloadResult] = useState(null);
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

  const openLive = (url) => {
    setOpenUrl(url);
    setOpenCount((n) => n + 1); // remounts the view, so the same address can be opened twice
    liveView.current.scrollIntoView({ behavior: 'smooth' });
  };

  const download = async (start) => {
    setDownloading(true);
    setDownloadResult(null);
    setDownloadResult(await start());
    setDownloading(false);
  };
  const downloadPost = (code) => download(() => window.api.downloadPost(code));
  const downloadStory = (url) => download(() => window.api.downloadStory(url));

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
          {profile.platform === 'instagram' && (
            <button
              className="btn btn-primary story-button"
              onClick={() => openLive(`https://www.instagram.com/stories/${encodeURIComponent(profile.username)}/`)}
            >
              Watch 24-hour story
            </button>
          )}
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
          <PostGrid targetId={Number(id)} onOpen={openLive} onDownload={downloadPost} busy={downloading} />
          <div ref={liveView}>
            {openUrl && (
              <button className="btn btn-primary live-action" onClick={() => openLive(null)}>
                Back to full profile
              </button>
            )}
            <LiveView
              key={openCount}
              url={openUrl || `https://www.instagram.com/${encodeURIComponent(profile.username)}/`}
              onDownloadPost={downloadPost}
              onDownloadStory={downloadStory}
              busy={downloading}
            />
          </div>
          {(downloading || downloadResult) && (
            <div className="download-status" role="status">
              <span>{downloading ? 'Downloading…' : downloadResult.output}</span>
              {downloadResult?.ok && (
                <button className="btn btn-primary" onClick={() => window.api.openDownloads()}>Open folder</button>
              )}
              {downloadResult && (
                <button className="btn" onClick={() => setDownloadResult(null)}>Close</button>
              )}
            </div>
          )}
        </>
      )}
    </div>
  );
}

export default Profile;
