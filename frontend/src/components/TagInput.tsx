import React, { useState } from "react";
import { Plus, X } from "lucide-react";

interface TagInputProps {
  label: string;
  values: string[];
  onChange: (next: string[]) => void;
  placeholder?: string;
  suggestions?: string[];
  hint?: string;
  id?: string;
}

export function TagInput({
  label,
  values,
  onChange,
  placeholder = "Type and press Enter",
  suggestions = [],
  hint,
  id,
}: TagInputProps) {
  const [draft, setDraft] = useState("");

  const addValue = (raw: string) => {
    const cleaned = raw.trim().replace(/\s+/g, " ");
    if (!cleaned) return;
    if (values.some((item) => item.toLowerCase() === cleaned.toLowerCase())) {
      setDraft("");
      return;
    }
    onChange([...values, cleaned]);
    setDraft("");
  };

  const removeValue = (target: string) => {
    onChange(values.filter((item) => item !== target));
  };

  const handleKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "Enter" || event.key === ",") {
      event.preventDefault();
      addValue(draft);
    }
  };

  const availableSuggestions = suggestions.filter(
    (item) => !values.some((v) => v.toLowerCase() === item.toLowerCase()),
  );

  return (
    <div className="field">
      <label className="field-label" htmlFor={id}>
        {label}
      </label>

      <div className="tag-input-row">
        <input
          id={id}
          type="text"
          className="field-input"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={placeholder}
        />
        <button
          type="button"
          className="btn btn-secondary"
          onClick={() => addValue(draft)}
          disabled={!draft.trim()}
        >
          <Plus size={14} />
          <span>Add</span>
        </button>
      </div>

      {values.length > 0 && (
        <div className="tag-list">
          {values.map((tag) => (
            <span key={tag} className="tag-chip">
              <span>{tag}</span>
              <button
                type="button"
                className="tag-chip-remove"
                onClick={() => removeValue(tag)}
                aria-label={`Remove ${tag}`}
              >
                <X size={12} />
              </button>
            </span>
          ))}
        </div>
      )}

      {availableSuggestions.length > 0 && (
        <div className="tag-suggestions">
          <span className="tag-suggestions-label">Suggestions:</span>
          {availableSuggestions.slice(0, 8).map((item) => (
            <button
              key={item}
              type="button"
              className="tag-suggestion-btn"
              onClick={() => addValue(item)}
            >
              + {item}
            </button>
          ))}
        </div>
      )}

      {hint && <span className="field-hint">{hint}</span>}
    </div>
  );
}
