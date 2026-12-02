export function SsemsLogo({
  variant = 'full',
  size = 40,
  showSubtitle = true,
  subtitle = 'Campus Connect',
  className = '',
}) {
  const icon = (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      role="img"
      aria-label="SSEMS — Student Society & Event Management System"
      style={{ flexShrink: 0, display: 'block' }}
    >
      <title>SSEMS — Student Society &amp; Event Management System</title>
      <defs>
        <linearGradient id="ssems-badge-grad" x1="4" y1="2" x2="36" y2="38" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#6C6AF2" />
          <stop offset="100%" stopColor="#5E5CE6" />
        </linearGradient>
      </defs>

      {/* Rounded geometric badge */}
      <rect x="2" y="2" width="36" height="36" rx="11" fill="url(#ssems-badge-grad)" />
      <rect
        x="2.75"
        y="2.75"
        width="34.5"
        height="34.5"
        rx="10.25"
        stroke="#FFFFFF"
        strokeOpacity="0.16"
        strokeWidth="1.5"
      />

      {/* Community / society network arcs connecting 3 nodes */}
      <path
        d="M11.5 16.5C13.8 12.6 16.8 11 20 11C23.2 11 26.2 12.6 28.5 16.5"
        stroke="#FFFFFF"
        strokeOpacity="0.72"
        strokeWidth="1.75"
        strokeLinecap="round"
      />
      <circle cx="11.5" cy="16.5" r="2.3" fill="#FFFFFF" />
      <circle cx="28.5" cy="16.5" r="2.3" fill="#FFFFFF" />
      {/* Complementary mint accent hub representing campus community */}
      <circle cx="20" cy="11.2" r="2.7" fill="#34D399" stroke="#FFFFFF" strokeWidth="1.2" />

      {/* Open book / academic pillars */}
      <path
        d="M9.5 22.2C9.5 21.1 10.4 20.2 11.5 20.2C14.8 20.2 17.8 21.3 20 23.2C22.2 21.3 25.2 20.2 28.5 20.2C29.6 20.2 30.5 21.1 30.5 22.2V28.6C30.5 29.3 29.8 29.8 29.1 29.6C26 28.8 22.6 29.4 20 31C17.4 29.4 14 28.8 10.9 29.6C10.2 29.8 9.5 29.3 9.5 28.6V22.2Z"
        stroke="#FFFFFF"
        strokeWidth="2.1"
        strokeLinejoin="round"
      />
      <path
        d="M20 23.2V30.8"
        stroke="#FFFFFF"
        strokeWidth="2"
        strokeLinecap="round"
      />
    </svg>
  )

  if (variant === 'icon') {
    return (
      <span className={`ssems-logo ssems-logo-icon ${className}`.trim()}>
        {icon}
      </span>
    )
  }

  return (
    <div className={`ssems-logo ssems-logo-full ${className}`.trim()}>
      {icon}
      <div className="ssems-logo-text">
        <span className="ssems-wordmark">SSEMS</span>
        {showSubtitle && <span className="ssems-subtitle">{subtitle}</span>}
      </div>
    </div>
  )
}
