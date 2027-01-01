import React, { useState, useEffect, useRef } from 'react';
import { useParams } from 'react-router-dom';
import LiveView from './LiveView';
import PostGrid from './PostGrid';
import HikerStories from '../components/HikerStories';
import UsernameSearch from '../components/UsernameSearch';
import PostAnalysis from '../components/PostAnalysis';
import DossierSearch from '../components/DossierSearch';
import InstagramAvatar, { formatCount } from '../components/InstagramAvatar';
import '../styles/Profile.css';
import '../styles/Instagram.css';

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
            {profile.platform === 'instagram' && (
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
          </div>
          <div className="ig-stats">
            <span><b>{formatCount(profile.post_count)}</b> posts</span>
            <span><b>{formatCount(profile.follower_count)}</b> followers</span>
            <span><b>{formatCount(profile.following_count)}</b> following</span>
          </div>
          <div className="ig-bio">
            <b>{profile.display_name}</b>
            {profile.is_private ? <div className="ig-muted">Private account</div> : null}
            <div>{profile.bio}</div>
          </div>
        </div>
      </header>

      {profile.platform === 'instagram' && (
        <>
          <div className="profile-tools">
            <HikerStories targetId={Number(id)} />
            <UsernameSearch username={profile.username} />
            <DossierSearch username={profile.username} displayName={profile.display_name} />
          </div>
          <PostAnalysis targetId={Number(id)} />
          <PostGrid targetId={Number(id)} owner={owner}onOpen={openLive} onDownload={downloadPost} busy={downloading} />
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
