import { useEffect, useState } from "react";

const CONSENT_KEY = "face_recognition_consent_v1";

export function hasStoredConsent(): boolean {
  return localStorage.getItem(CONSENT_KEY) === "1";
}

interface ConsentGateProps {
  onAccepted: () => void;
}

export default function ConsentGate({ onAccepted }: ConsentGateProps) {
  const [dissolving, setDissolving] = useState(false);

  function accept() {
    setDissolving(true);
  }

  useEffect(() => {
    if (!dissolving) return;
    const id = window.setTimeout(() => {
      localStorage.setItem(CONSENT_KEY, "1");
      onAccepted();
    }, 450);
    return () => clearTimeout(id);
  }, [dissolving, onAccepted]);

  return (
    <div className={`consent-gate ${dissolving ? "dissolve" : ""}`}>
      <div className="consent-gate-inner">
        <span className="consent-icon" aria-hidden="true">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
            <path
              d="M12 3l7 3v5c0 4.5-3 8.5-7 10-4-1.5-7-5.5-7-10V6l7-3z"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinejoin="round"
            />
          </svg>
        </span>
        <p className="consent-title">Biometric consent</p>
        <p className="consent-body">
          Face templates are stored as numeric embeddings on this device only — never as photos. You can delete them
          anytime from People.
        </p>
        <button type="button" className="consent-btn" onClick={accept} disabled={dissolving}>
          I understand — continue
        </button>
      </div>
    </div>
  );
}
