import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link, useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import { ArrowRight, ShieldCheck } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { BrandLogo } from '../components/BrandLogo';
import { SeoHead } from '../components/SeoHead';
import { Button, Input } from '../components/ui';

const schema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
});

type FormValues = z.infer<typeof schema>;

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: FormValues) => {
    try {
      const user = await login(values.email, values.password);
      toast.success(`Welcome back, ${user.full_name}`);
      if (user.role_name === 'super_admin') navigate('/admin');
      else navigate('/dashboard');
    } catch (err: any) {
      toast.error(err.message || 'Sign in failed');
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 flex flex-col lg:flex-row">
      <SeoHead
        title="Sign In | PharmaWeb"
        description="Sign in to your PharmaWeb pharmacy account."
        path="/login"
        noindex
      />
      <div className="hidden lg:flex lg:w-1/2 bg-gradient-to-br from-brand-950 via-brand-900 to-brand-700 text-white p-12 flex-col justify-between relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(#6EE7B7_1px,transparent_1px)] [background-size:24px_24px] opacity-10" />
        <Link to="/" className="relative z-10 inline-block">
          <BrandLogo dark className="h-9 w-auto" />
        </Link>
        <div className="relative z-10 max-w-md space-y-4">
          <h2 className="text-3xl font-extrabold leading-tight">
            Manage inventory, GST invoices &amp; your public pharmacy site from one secure console.
          </h2>
          <p className="text-brand-100 text-sm leading-relaxed">
            Strict tenant isolation ensures every pharmacy accesses only its own records, batches, invoices, and private licence documents.
          </p>
        </div>
        <div className="relative z-10 flex items-center gap-2 text-xs text-brand-200">
          <ShieldCheck className="h-4 w-4 text-brand-300" /> Role-based access for owners, pharmacists, staff &amp; platform admins.
        </div>
      </div>

      <div className="flex-1 flex items-center justify-center p-6 sm:p-10">
        <div className="w-full max-w-md space-y-8">
          <div className="text-center lg:text-left">
            <Link to="/" className="inline-block lg:hidden mb-6">
              <BrandLogo variant="main" className="h-24 w-auto mx-auto" />
            </Link>
            <h1 className="text-2xl font-bold text-brand-950">Sign in to PharmaWeb</h1>
            <p className="text-sm text-slate-500 mt-1">Enter your pharmacy or admin account credentials.</p>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-2xl border border-slate-200 shadow-card p-6 sm:p-8 space-y-4">
            <Input label="Email Address" type="email" inputMode="email" autoComplete="email" placeholder="you@pharmacy.in" {...register('email')} error={errors.email?.message} />
            <Input label="Password" type="password" autoComplete="current-password" placeholder="••••••••" {...register('password')} error={errors.password?.message} />
            <Button type="submit" size="lg" loading={isSubmitting} className="w-full mt-2">
              Sign In <ArrowRight className="h-4 w-4" />
            </Button>
          </form>

          <p className="text-center text-sm text-slate-600">
            New pharmacy?{' '}
            <Link to="/register" className="font-semibold text-brand-700 hover:underline">
              Create your PharmaWeb account
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
