export function BrandLogo({
  variant = 'horizontal',
  dark = false,
  className = 'h-9 w-auto',
}: {
  variant?: 'horizontal' | 'icon' | 'main';
  dark?: boolean;
  className?: string;
}) {
  let src = '/branding/pharmaweb-logo-horizontal.svg';
  let w = 280;
  let h = 64;
  if (variant === 'icon') {
    src = '/branding/pharmaweb-logo-icon.svg';
    w = 64;
    h = 64;
  } else if (variant === 'main') {
    src = '/branding/pharmaweb-logo-main.svg';
    w = 280;
    h = 220;
  } else if (dark) {
    src = '/branding/pharmaweb-logo-dark.svg';
  }

  return <img src={src} alt="PharmaWeb" width={w} height={h} className={className} />;
}
