import { useCallback, useEffect, useState } from 'react';

const STORAGE_KEY = 'selectedTargetId';

export const errorText = (error) => error.message.replace(/^Error invoking remote method '[^']+': (Error: )?/, '');

export const creditsChanged = () => window.dispatchEvent(new Event('credits:updated'));

export function useTargets() {
  const [targets, setTargets] = useState(null);
  const [targetId, setTargetId] = useState(null);

  useEffect(() => {
    window.api.getTargets().then((list) => {
      const saved = Number(localStorage.getItem(STORAGE_KEY));
      setTargets(list);
      setTargetId((list.find((t) => t.id === saved) || list[0])?.id ?? null);
    });
  }, []);

  const select = useCallback((id) => {
    localStorage.setItem(STORAGE_KEY, id);
    setTargetId(id);
  }, []);

  return { targets, targetId, select };
}

// Runs one request at a time and keeps its error for display.
export function useTask() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);

  const run = useCallback(async (task) => {
    setBusy(true);
    setError(null);
    try {
      return await task();
    } catch (err) {
      setError(errorText(err));
      return undefined;
    } finally {
      setBusy(false);
    }
  }, []);

  return { busy, error, run };
}

const USER_KEY = 'userId';

// The signed-in user of this computer. Every page and the badge follow the same value.
export function useUser() {
  const [userId, setUserId] = useState(() => Number(localStorage.getItem(USER_KEY)) || null);

  useEffect(() => {
    const update = () => setUserId(Number(localStorage.getItem(USER_KEY)) || null);
    window.addEventListener('user:changed', update);
    return () => window.removeEventListener('user:changed', update);
  }, []);

  const change = useCallback((id) => {
    if (id) localStorage.setItem(USER_KEY, id);
    else localStorage.removeItem(USER_KEY);
    window.dispatchEvent(new Event('user:changed'));
  }, []);

  return [userId, change];
}

export function creditErrorText(error) {
  const text = errorText(error);
  if (text === 'INSUFFICIENT_CREDITS') return 'Not enough credits — go to the Credits page to top up.';
  if (text === 'LOGIN_REQUIRED') return 'Please sign in on the Credits page first.';
  return text;
}
