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
