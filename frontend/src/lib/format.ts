export function formatINR(value: number | string | null | undefined): string {
  const num = Number(value || 0);
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 2,
  }).format(num);
}

export function formatDate(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleDateString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
  });
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return 'Never';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString('en-IN', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function roleLabel(role: string): string {
  switch (role) {
    case 'super_admin':
      return 'Super Admin';
    case 'pharmacy_owner':
      return 'Pharmacy Owner';
    case 'pharmacist':
      return 'Pharmacist';
    case 'pharmacy_staff':
      return 'Staff';
    default:
      return role;
  }
}

export function statusColor(status: string): string {
  const s = status.toLowerCase();
  if (['active', 'completed', 'verified', 'good', 'complete', 'resolved', 'paid'].includes(s)) {
    return 'bg-emerald-50 text-emerald-700 border-emerald-200';
  }
  if (['pending', 'pending_payment', 'pending_verification', 'trial', 'near_expiry', 'open', 'partially_returned', 'stock_update_overdue', 'overdue'].includes(s)) {
    return 'bg-amber-50 text-amber-700 border-amber-200';
  }
  if (['expired', 'cancelled', 'suspended', 'rejected', 'missing', 'incomplete', 'returned'].includes(s)) {
    return 'bg-rose-50 text-rose-700 border-rose-200';
  }
  return 'bg-slate-100 text-slate-700 border-slate-200';
}
