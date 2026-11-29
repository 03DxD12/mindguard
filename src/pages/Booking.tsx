import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '../components/Card';
import { Button } from '../components/Button';
import { Input } from '../components/Input';

export const Booking: React.FC = () => {
  const navigate = useNavigate();
  const [date, setDate] = useState('');
  const [time, setTime] = useState('09:00');
  const [mode, setMode] = useState<'online' | 'f2f'>('online');
  const [error, setError] = useState<string | null>(null);
  const [submittedPreview, setSubmittedPreview] = useState(false);

  const today = new Date().toISOString().split('T')[0];

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!date) {
      setError('Please select a preferred date first.');
      return;
    }
    setSubmittedPreview(true);
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-2">
        <Button variant="ghost" size="sm" aria-label="Back to dashboard" onClick={() => navigate('/dashboard')}>
          ←
        </Button>
        <h3 className="text-xl font-bold text-primary m-0">Book Counselor</h3>
      </div>

      <Card className="flex flex-col gap-4">
        <p className="text-sm text-gray-600 m-0">
          Pilot preview: live online scheduling is not connected yet. Submit below to prepare your preferred slot details for the LSPU-SPCC Guidance Office.
        </p>

        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div>
            <label htmlFor="booking-date" className="font-bold mb-2 block">Select a date</label>
            <Input
              id="booking-date"
              type="date"
              min={today}
              value={date}
              onChange={(e) => {
                setDate(e.target.value);
                setSubmittedPreview(false);
              }}
              className="w-full"
            />
          </div>

          <div>
            <label htmlFor="booking-time" className="font-bold mb-2 block">Select time</label>
            <select
              id="booking-time"
              value={time}
              onChange={(e) => {
                setTime(e.target.value);
                setSubmittedPreview(false);
              }}
              className="w-full p-3 rounded-xl border border-gray-200 bg-white"
            >
              <option value="09:00">9:00 AM - 10:00 AM</option>
              <option value="10:00">10:00 AM - 11:00 AM</option>
              <option value="14:00">2:00 PM - 3:00 PM</option>
            </select>
          </div>

          <div>
            <span className="font-bold mb-2 block">Mode</span>
            <div className="flex gap-4">
              <label className="flex items-center gap-2">
                <input
                  type="radio"
                  name="mode"
                  value="online"
                  checked={mode === 'online'}
                  onChange={() => setMode('online')}
                /> Online (Zoom)
              </label>
              <label className="flex items-center gap-2">
                <input
                  type="radio"
                  name="mode"
                  value="f2f"
                  checked={mode === 'f2f'}
                  onChange={() => setMode('f2f')}
                /> Face-to-Face (LSPU)
              </label>
            </div>
          </div>

          {error && (
            <div role="alert" className="text-sm text-red-700 bg-red-50 p-3 rounded-xl">
              {error}
            </div>
          )}

          {submittedPreview && (
            <div role="status" className="text-sm text-teal-900 bg-teal-50 border border-teal-200 p-3 rounded-xl">
              Preview saved locally for <strong>{date}</strong> at <strong>{time}</strong> ({mode === 'online' ? 'Online' : 'Face-to-Face'}). No external appointment was created — please coordinate with the LSPU-SPCC Guidance Office or visit Emergency Resources if you need immediate support.
            </div>
          )}

          <Button type="submit" className="w-full mt-2">Prepare Booking Request</Button>
        </form>
      </Card>
    </div>
  );
};
