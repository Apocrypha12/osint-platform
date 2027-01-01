import React, { useState, useContext, useEffect } from 'react';
import { AuthContext } from '../context/AuthContext';
import '../styles/CheckoutPage.css';

export default function CheckoutPage() {
  const { userId, creditsBalance, setCreditsBalance } = useContext(AuthContext);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');
  const [selectedPackage, setSelectedPackage] = useState(null);

  useEffect(() => {
    if (userId) {
      loadBalance();
    }
  }, [userId]);

  const loadBalance = async () => {
    try {
      const result = await window.api.getCreditsBalance(parseInt(userId));
      if (result.ok) {
        setCreditsBalance(result.balance);
      }
    } catch (err) {
      console.error('Error loading balance:', err);
    }
  };

  const packages = [
    { id: 'starter', name: 'Starter', credits: 100, price: 99 },
    { id: 'pro', name: 'Pro', credits: 500, price: 399 },
    { id: 'enterprise', name: 'Enterprise', credits: 2000, price: 999 },
  ];

  const handlePurchase = async (pkg) => {
    if (!userId) {
      setMessage('Please sign in first');
      return;
    }

    setLoading(true);
    setMessage('Processing payment...');

    try {
      // In a real app, this would integrate with Stripe
      // For now, we'll simulate the purchase with a session ID
      const stripeSessionId = `sess_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

      const result = await window.api.grantCredits({
        userId: parseInt(userId),
        credits: pkg.credits,
        cents: pkg.price,
        stripeSessionId,
      });

      if (result.ok) {
        setCreditsBalance(result.new_balance);
        setMessage(`✅ Purchase successful! ${result.credits_granted} credits added. New balance: ${result.new_balance}`);
        setSelectedPackage(null);
      } else if (result.reason === 'duplicate') {
        setMessage('⚠️ This purchase was already processed');
      } else {
        setMessage(`❌ Error: ${result.error}`);
      }
    } catch (err) {
      setMessage(`❌ Error: ${err.message}`);
    } finally {
      setLoading(false);
    }
  };

  if (!userId) {
    return <div className="content-wrapper">Please sign in to purchase credits</div>;
  }

  return (
    <div className="content-wrapper checkout-page">
      <h1>💳 Purchase Credits</h1>

      <div className="balance-card">
        <h2>Current Balance</h2>
        <p className="credit-balance">{creditsBalance} credits</p>
      </div>

      <div className="packages-grid">
        {packages.map((pkg) => (
          <div key={pkg.id} className={`package-card ${selectedPackage?.id === pkg.id ? 'selected' : ''}`}>
            <h3>{pkg.name}</h3>
            <p className="credits">{pkg.credits} credits</p>
            <p className="price">${(pkg.price / 100).toFixed(2)}</p>
            <button
              onClick={() => handlePurchase(pkg)}
              disabled={loading}
              className="btn btn-primary"
            >
              {loading ? 'Processing...' : 'Buy Now'}
            </button>
          </div>
        ))}
      </div>

      {message && (
        <div className={`message ${message.includes('✅') ? 'success' : message.includes('❌') ? 'error' : ''}`}>
          {message}
        </div>
      )}

      <div className="pricing-info">
        <h3>💡 How Credits Work</h3>
        <ul>
          <li>AI Insights: 10 credits per target</li>
          <li>Sentiment Analysis: 5 credits per target</li>
          <li>Free Tools: No credits required</li>
        </ul>
      </div>
    </div>
  );
}
