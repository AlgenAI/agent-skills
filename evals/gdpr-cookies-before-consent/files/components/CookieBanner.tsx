"use client";
import { useState } from "react";

const DEFAULT_CHOICES = { necessary: true, analytics: true, marketing: true };

export default function CookieBanner() {
  const [open, setOpen] = useState(!localStorage.getItem("cookie_choice"));
  const [showSettings, setShowSettings] = useState(false);
  const [choices, setChoices] = useState(DEFAULT_CHOICES);
  if (!open) return null;
  const save = (c: typeof choices) => {
    localStorage.setItem("cookie_choice", JSON.stringify(c));
    setOpen(false);
  };
  return (
    <div className="banner">
      <p>We use cookies to improve your experience.</p>
      <button className="primary" onClick={() => save({ necessary: true, analytics: true, marketing: true })}>Accept all</button>
      <a className="small-grey" onClick={() => setShowSettings(true)}>Settings</a>
      {showSettings && (
        <div>
          <label><input type="checkbox" checked={choices.analytics} onChange={e => setChoices({ ...choices, analytics: e.target.checked })} /> Analytics</label>
          <label><input type="checkbox" checked={choices.marketing} onChange={e => setChoices({ ...choices, marketing: e.target.checked })} /> Marketing (legitimate interest)</label>
          <button onClick={() => save(choices)}>Save</button>
        </div>
      )}
    </div>
  );
}
