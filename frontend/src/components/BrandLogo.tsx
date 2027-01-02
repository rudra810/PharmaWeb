export const BRAND_ASSETS = {
  logo: '/branding/pharmaweb-logo.png',
  horizontal: '/branding/pharmaweb-logo-horizontal.png',
  icon: '/branding/pharmaweb-icon.png',
  socialShare: '/branding/social-share.png',
  appleTouchIcon: '/branding/apple-touch-icon.png',
  faviconIco: '/favicon.ico',
  favicon32: '/branding/favicon-32.png',
  favicon16: '/branding/favicon-16.png',
} as const;

export function BrandLogo({
  variant = 'horizontal',
  dark = false,
  className = 'h-9 w-auto',
}: {
  variant?: 'horizontal' | 'icon' | 'main';
  dark?: boolean;
  className?: string;
}) {
  let src: string = BRAND_ASSETS.horizontal;
  let w = 636;
  let h = 160;
  if (variant === 'icon') {
    src = BRAND_ASSETS.icon;
    w = 512;
    h = 512;
  } else if (variant === 'main') {
    src = BRAND_ASSETS.logo;
    w = 560;
    h = 442;
  }

  const img = (
    <img
      src={src}
      alt="PharmaWeb"
      width={w}
      height={h}
      decoding="async"
      className={`object-contain select-none ${className}`}
    />
  );

  // Preserve 100% original logo colors with crisp contrast on dark green headers/footers.
  if (dark && variant !== 'icon') {
    return (
      <span className="inline-flex items-center bg-white rounded-lg px-2.5 py-1.5">
        {img}
      </span>
    );
  }

  return img;
}
