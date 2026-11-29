import React from "react";
import styles from "./layout/AdminLayout.module.css";
import { format } from "date-fns";
import { getAuthHeaders } from "../../services/storage";

interface Alert {
  id?: number;
  session_id: string;
  risk_level: number;
  mood: string;
  action: string;
  timestamp: string;
  is_reviewed?: boolean;
}

interface AlertsPanelProps {
  alerts: Alert[];
  onReviewed?: () => void;
}

export default function AlertsPanel({ alerts, onReviewed }: AlertsPanelProps) {
  const [reviewError, setReviewError] = React.useState<string | null>(null);

  if (!alerts || alerts.length === 0) return null;

  const markReviewed = async (alert: Alert) => {
    if (!alert.id) return;
    setReviewError(null);

    try {
      const res = await fetch(`/api/admin/alerts/${alert.id}/review`, {
        method: 'PUT',
        headers: { ...getAuthHeaders() }
      });

      if (!res.ok) {
        throw new Error(`Review failed: ${res.status}`);
      }

      onReviewed?.();
    } catch (error) {
      console.error('Failed to mark alert as reviewed', error);
      setReviewError('Could not mark this alert as reviewed. Please try again.');
    }
  };

  return (
    <div className={styles.alertsPanel}>
      <h2 className={styles.alertsTitle}>
        <span role="img" aria-label="alert">âš ï¸</span> Crisis Alerts Detected ({alerts.length})
      </h2>
      {reviewError && <div role="alert" style={{ color: "#b91c1c", backgroundColor: "#fef2f2", padding: "0.5rem 0.75rem", borderRadius: "0.375rem", marginBottom: "0.75rem", fontSize: "0.875rem" }}>{reviewError}</div>}`r`n      <div className={styles.alertsList}>
        {alerts.map((alert, idx) => {
          let formattedTime = alert.timestamp;
          try {
             formattedTime = format(new Date(alert.timestamp), "MMM d, h:mm a");
          } catch(e) {}

          return (
            <div key={`${alert.session_id}-${idx}`} className={styles.alertItem}>
              <div>
                <div className={styles.alertText}>
                  <strong>Level {alert.risk_level} Risk</strong> detected in session: <code>{alert.session_id}</code>
                </div>
                <div style={{ fontSize: "0.875rem", color: "#b91c1c", marginTop: "0.25rem" }}>
                  Action Triggered: <strong>{alert.action || "Unknown"}</strong> â€¢ Mood: {alert.mood} â€¢ {formattedTime}
                </div>
              </div>
              <button 
                className={styles.reviewBtn}
                onClick={() => markReviewed(alert)}
                disabled={alert.is_reviewed}
              >
                {alert.is_reviewed ? 'Reviewed' : 'Mark as Reviewed'}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
