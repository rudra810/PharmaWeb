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
  if (variant === 'icon') src = '/branding/pharmaweb-logo-icon.svg';
  else if (variant === 'main') src = '/branding/pharmaweb-logo-main.svg';
  else if (dark) src = '/branding/pharmaweb-logo-dark.svg';

  return <img src={src} alt="PharmaWeb" className={className} />;
}
