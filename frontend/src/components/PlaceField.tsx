import { KeyboardEvent, useEffect, useLayoutEffect, useRef, useState } from "react";
import { flushSync } from "react-dom";
import { geocode } from "../api";
import type { Place } from "../types";

type PlaceFieldProps = {
  id: string;
  label: string;
  placeholder: string;
  place: Place | null;
  onSelect: (place: Place | null) => void;
};

export function PlaceField({ id, label, placeholder, place, onSelect }: PlaceFieldProps) {
  const [query, setQuery] = useState(place?.label ?? "");
  const [text, setText] = useState(place?.label ?? "");
  const [options, setOptions] = useState<Place[]>([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [message, setMessage] = useState<string | null>(null);
  const boxRef = useRef<HTMLDivElement>(null);
  const requestId = useRef(0);
  const acceptedRef = useRef(place?.label ?? "");
  const inlineRef = useRef<Place | null>(null);
  const selectionRef = useRef<number | null>(null);
  const commitRef = useRef<(option: Place) => void>(() => {});

  useEffect(() => {
    if (query === acceptedRef.current) {
      setOptions([]);
      setMessage(null);
      return;
    }
    const typed = query.trim();
    if (query !== typed || typed.length < 2) {
      setOptions([]);
      setMessage(null);
      inlineRef.current = null;
      return;
    }
    const current = ++requestId.current;
    setOptions([]);
    setMessage(null);
    const timer = window.setTimeout(async () => {
      try {
        const found = rankMatches(await geocode(typed), typed);
        if (current !== requestId.current) return;
        setOptions(found);
        setMessage(found.length === 0 ? "No matching places." : null);
        setOpen(true);
        const completion = found[0];
        const field = document.getElementById(id);
        const focused = field instanceof HTMLInputElement && document.activeElement === field;
        if (
          completion &&
          completion.label.length > typed.length &&
          completion.label.toLowerCase().startsWith(typed.toLowerCase())
        ) {
          setActive(0);
          if (focused) {
            inlineRef.current = completion;
            selectionRef.current = typed.length;
            setText(completion.label);
          } else {
            commitRef.current(completion);
          }
        } else {
          inlineRef.current = null;
          setActive(0);
        }
      } catch (error) {
        if (current !== requestId.current) return;
        setOptions([]);
        inlineRef.current = null;
        setMessage(error instanceof Error ? error.message : "Place search failed.");
        setOpen(true);
      }
    }, 300);
    return () => window.clearTimeout(timer);
  }, [query, id]);

  useLayoutEffect(() => {
    const start = selectionRef.current;
    if (start == null) return;
    selectionRef.current = null;
    const field = document.getElementById(id);
    if (field instanceof HTMLInputElement && document.activeElement === field) {
      field.setSelectionRange(start, field.value.length);
    }
  }, [text, id]);

  useEffect(() => {
    const close = (event: MouseEvent) => {
      if (!boxRef.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, []);

  function commit(option: Place) {
    acceptedRef.current = option.label;
    inlineRef.current = null;
    setQuery(option.label);
    setText(option.label);
    // The parent must see the place before a click on Plan routes submits the form.
    flushSync(() => onSelect(option));
    setOpen(false);
  }

  commitRef.current = commit;

  function highlight(index: number) {
    const option = options[index];
    if (!option) return;
    inlineRef.current = option;
    selectionRef.current = 0;
    setActive(index);
    setText(option.label);
    setOpen(true);
  }

  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "Escape") {
      setOpen(false);
      inlineRef.current = null;
      setText(query);
      return;
    }
    if (!open || options.length === 0) return;
    if (event.key === "ArrowDown") {
      event.preventDefault();
      highlight(Math.min(active + 1, options.length - 1));
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      highlight(Math.max(active - 1, 0));
    } else if (event.key === "Enter") {
      event.preventDefault();
      commit(options[active] ?? options[0]);
    }
  }

  return (
    <div className="field" ref={boxRef}>
      <label htmlFor={id}>{label}</label>
      <div className="control">
        <input
          id={id}
          className={place ? "chosen" : undefined}
          value={text}
          placeholder={placeholder}
          autoComplete="off"
          role="combobox"
          aria-autocomplete="both"
          aria-expanded={open}
          aria-controls={`${id}-list`}
          aria-activedescendant={open && options[active] ? `${id}-option-${active}` : undefined}
          onChange={(event) => {
            const next = event.target.value;
            inlineRef.current = null;
            setQuery(next);
            setText(next);
            onSelect(null);
            setOpen(true);
          }}
          onKeyDown={onKeyDown}
          onFocus={() => {
            if (options.length > 0 || message) setOpen(true);
          }}
          onBlur={() => {
            const match = inlineRef.current;
            if (match && text === match.label) commit(match);
          }}
        />
      </div>
      {open && (options.length > 0 || message) && (
        <ul id={`${id}-list`} role="listbox" className="suggestions">
          {options.map((option, index) => (
            <li key={`${option.lat},${option.lon}`}>
              <button
                id={`${id}-option-${index}`}
                type="button"
                role="option"
                aria-selected={index === active}
                onMouseDown={(event) => event.preventDefault()}
                onMouseEnter={() => setActive(index)}
                onClick={() => commit(option)}
              >
                {option.label}
              </button>
            </li>
          ))}
          {message && options.length === 0 && <li className="empty">{message}</li>}
        </ul>
      )}
    </div>
  );
}

function rankMatches(found: Place[], typed: string): Place[] {
  const needle = typed.toLowerCase();
  const domestic: Place[] = [];
  const prefix: Place[] = [];
  const rest: Place[] = [];
  for (const item of found) {
    const label = item.label.toLowerCase();
    if (!label.startsWith(needle)) rest.push(item);
    else if (label.endsWith("united states")) domestic.push(item);
    else prefix.push(item);
  }
  return [...domestic, ...prefix, ...rest];
}
