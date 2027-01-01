import React, { useState, useContext } from 'react';
import { useNavigate } from 'react-router-dom';
import { AuthContext } from '../context/AuthContext';
import '../styles/SignIn.css';

export default function SignIn() {
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const { login } = useContext(AuthContext);
  const navigate = useNavigate();

  const handleSignIn = (e) => {
    e.preventDefault();
    if (!email || !email.includes('@')) {
      setError('Please enter a valid email');
      return;
    }

    // Simple demo: use email as user ID
    const userId = email.split('@')[0].replace(/[^a-z0-9]/gi, '');
    login(userId);
    navigate('/');
  };

  return (
    <div className="signin-container">
      <div className="signin-card">
        <h1>🔐 Sign In</h1>
        <form onSubmit={handleSignIn}>
          <div className="form-group">
            <label>Email Address</label>
            <input
              type="email"
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                setError('');
              }}
              placeholder="you@example.com"
            />
          </div>
          {error && <div className="error-message">{error}</div>}
          <button type="submit" className="btn btn-primary">
            Sign In
          </button>
        </form>
        <p className="demo-note">Demo: Use any email to sign in</p>
      </div>
    </div>
  );
}
