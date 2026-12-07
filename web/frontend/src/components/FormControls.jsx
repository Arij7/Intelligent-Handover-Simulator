import { useEffect, useState } from 'react';

export function SliderField({ label, unit, value, min, max, step = 1, decimals = 0, onChange }) {
  const percent = ((value - min) / (max - min)) * 100;
  return (
    <div className="field">
      <div className="field-head">
        <span className="field-label">{label}</span>
        <span className="field-value">
          {Number(value).toFixed(decimals)}
          {unit && <small> {unit}</small>}
        </span>
      </div>
      <input
        className="slider"
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        aria-label={label}
        style={{ '--fill': `${percent}%` }}
        onChange={(event) => onChange(Number(event.target.value))}
      />
    </div>
  );
}

export function Segmented({ options, value, onChange, renderLabel = (option) => option, ariaLabel }) {
  return (
    <div className="segmented" role="radiogroup" aria-label={ariaLabel}>
      {options.map((option) => (
        <button
          key={option}
          type="button"
          role="radio"
          aria-checked={option === value}
          className={`segmented-item ${option === value ? 'active' : ''}`}
          onClick={() => onChange(option)}
        >
          {renderLabel(option)}
        </button>
      ))}
    </div>
  );
}

export function NumberField({ value, min, max, step, onCommit, ariaLabel }) {
  const [draft, setDraft] = useState(String(value));

  useEffect(() => {
    setDraft(String(value));
  }, [value]);

  const commit = () => {
    const parsed = Number(draft);
    if (draft.trim() === '' || !Number.isFinite(parsed)) {
      setDraft(String(value));
      return;
    }
    const clamped = Math.min(Math.max(parsed, min), max);
    setDraft(String(clamped));
    onCommit(clamped);
  };

  return (
    <input
      className="input"
      type="number"
      inputMode="decimal"
      value={draft}
      min={min}
      max={max}
      step={step}
      aria-label={ariaLabel}
      onChange={(event) => setDraft(event.target.value)}
      onBlur={commit}
      onKeyDown={(event) => {
        if (event.key === 'Enter') event.currentTarget.blur();
      }}
    />
  );
}