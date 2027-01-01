import React, { useState, useEffect, useRef } from 'react';
import { useParams } from 'react-router-dom';
import LiveView from './LiveView';
import PostGrid from './PostGrid';
import HikerStories from '../components/HikerStories';
import OtherAccounts from '../components/OtherAccounts';
import PostAnalysis from '../components/PostAnalysis';
import { platformName } from '../components/platforms';
import InstagramAvatar, { formatCount } from '../components/InstagramAvatar';
import '../styles/Profile.css';
import '../styles/Instagram.css';

const WITH_POSTS = ['instagram', 'tiktok', 'snapchat', 'x'];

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
        let profileData = await window.api.getProfile(id);
        // A target that was never read successfully still has a name to show.
        if (!profileData) {
          const target = (await window.api.getTargets()).find((t) => t.id === Number(id));
          if (target) profileData = { platform: target.platform, username: target.username };
        }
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

  const isInstagram = profile.platform === 'instagram';
  const owner = {
    targetId: id,
    username: profile.username,
    version: profile.id,
    hasPhoto: Boolean(profile.avatar_url),
  };

  return (
    <div className="profile ig">
      <header className="ig-header">
        <InstagramAvatar {...owner} size={150} />
        <div className="ig-header-info">
          <div className="ig-name-row">
            <h2>{profile.username}</h2>
            {isInstagram && (
              <>
                <button
                  className="ig-btn primary"
                  onClick={() => openLive(`https://www.instagram.com/stories/${encodeURIComponent(profile.username)}/`)}
                >
                  Watch story
                </button>
                <button
                  className="ig-btn"
                  onClick={() => openLive(`https://www.instagram.com/${encodeURIComponent(profile.username)}/`)}
                >
                  View on Instagram
                </button>
              </>
            )}
            {!isInstagram && (
              <button className="ig-btn primary" onClick={() => window.api.openTarget(Number(id))}>
                View on {platformName(profile.platform)}
              </button>
            )}
          </div>
          <div className="ig-stats">
            {(isInstagram || profile.post_count != null) && <span><b>{formatCount(profile.post_count)}</b> posts</span>}
            <span title={profile.follower_count?.toLocaleString()}><b>{formatCount(profile.follower_count)}</b> followers</span>
            {(isInstagram || profile.following_count != null) && (
              <span><b>{formatCount(profile.following_count)}</b> following</span>
            )}
          </div>
          <div className="ig-bio">
            <b>{profile.display_name}</b>
            {profile.is_private ? <div className="ig-muted">Private account</div> : null}
            <div>{profile.bio}</div>
          </div>
        </div>
      </header>

      {isInstagram && <div className="profile-tools"><HikerStories targetId={Number(id)} /></div>}
      <OtherAccounts key={profile.username} username={profile.username} displayName={profile.display_name} />
      <PostAnalysis targetId={Number(id)} />
      {WITH_POSTS.includes(profile.platform) && (
        <PostGrid
          targetId={Number(id)}
          platform={profile.platform}
          total={profile.post_count}
          owner={owner}
          onOpen={openLive}
          onDownload={downloadPost}
          busy={downloading}
        />
      )}

      {isInstagram && (
        <>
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
