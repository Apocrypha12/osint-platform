import React from 'react'

const HIDDEN = { position: 'absolute', width: 1, height: 1, overflow: 'hidden', opacity: 0 }

// Data is read through this Instagram page, so it has to stay loaded even when it is hidden.
export default function InstagramLogin({ needed }) {
  return (
    <>
      {needed && <p className="text-sm text-gray-600 my-2">Log in below, then click the button again.</p>}
      <div style={needed ? undefined : HIDDEN}>
        <webview className="instagram-view" src="https://www.instagram.com/" partition="persist:instagram" />
      </div>
    </>
  )
}
