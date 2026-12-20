interface BrandMarkProps {
  variant?: "light" | "dark";
}

export function BrandMark({ variant = "light" }: BrandMarkProps) {
  const strokeColor = variant === "dark" ? "#F7F5F0" : "#12233B";
  const accentColor = variant === "dark" ? "#7EC0C2" : "#2A7478";

  return (
    <div className={`brand ${variant === "dark" ? "brand-on-dark" : ""}`}>
      <svg
        width="26"
        height="26"
        viewBox="0 0 28 28"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
      >
        <rect
          x="1.5"
          y="1.5"
          width="25"
          height="25"
          rx="5"
          stroke={strokeColor}
          strokeWidth="1.5"
        />
        <path
          d="M8.5 19.5V8.5L19.5 19.5V8.5"
          stroke={strokeColor}
          strokeWidth="1.75"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="8.5" cy="8.5" r="1.9" fill={accentColor} />
        <circle cx="19.5" cy="19.5" r="1.9" fill={accentColor} />
      </svg>
      <span className="brand-name">NEUROPATH</span>
    </div>
  );
}
