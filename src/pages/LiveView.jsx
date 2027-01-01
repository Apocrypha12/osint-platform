import React, { useEffect, useRef, useState } from 'react';

const postCode = (url) => url.match(/\/(?:p|reel|tv)\/([\w-]+)/)?.[1];

function LiveView({ url, onDownloadPost, onDownloadStory, busy }) {
  const view = useRef(null);
  const [currentUrl, setCurrentUrl] = useState(url);

  useEffect(() => {
    const element = view.current;
    const update = () => setCurrentUrl(element.getURL());
    element.addEventListener('did-navigate', update);
    element.addEventListener('did-navigate-in-page', update);
    return () => {
      element.removeEventListener('did-navigate', update);
      element.removeEventListener('did-navigate-in-page', update);
    };
  }, []);

  const code = postCode(currentUrl);
  const isHighlight = currentUrl.includes('/stories/highlights/');
  const isStory = !isHighlight && /\/stories\/[\w.]+\/\d+/.test(currentUrl);

  let label = 'Open a post, story or highlight below to download it';
  if (code) label = 'Download this post';
  else if (isHighlight) label = 'Download this whole highlight';
  else if (isStory) label = 'Download this story';

  const download = () => (code ? onDownloadPost(code) : onDownloadStory(view.current.getURL()));

  return (
    <>
      <button
        className="btn btn-primary live-action"
        disabled={busy || !(code || isHighlight || isStory)}
        onClick={download}
      >
        {busy ? 'Downloading…' : label}
      </button>
      <webview ref={view} className="instagram-view" src={url} partition="persist:instagram" />
    </>
  );
}

export default LiveView;
