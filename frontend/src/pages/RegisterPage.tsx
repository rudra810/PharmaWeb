import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { toast } from 'sonner';
import { ArrowRight, CheckCircle2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { BrandLogo } from '../components/BrandLogo';
import { SeoHead } from '../components/SeoHead';
import { Button, Input } from '../components/ui';

const schema = z.object({
  pharmacy_name: z.string().min(2, 'Pharmacy name is required'),
  owner_name: z.string().min(2, 'Owner name is required'),
  email: z.string().email('Enter a valid email'),
  phone: z.string().min(8, 'Enter a valid phone number'),
  city: z.string().min(2, 'City is required'),
  state: z.string().min(2, 'State is required'),
  password: z.string().min(8, 'Minimum 8 characters required'),
  product_type: z.enum(['monthly_subscription', 'one_time_website']),
});

type FormValues = z.infer<typeof schema>;

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const initialPlan =
    params.get('plan') === 'one_time_website' ? 'one_time_website' : 'monthly_subscription';

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      state: 'Uttar Pradesh',
      product_type: initialPlan,
    },
  });

  const selectedPlan = watch('product_type');

  const onSubmit = async (values: FormValues) => {
    try {
      await registerUser(values);
      toast.success('Pharmacy account created! Complete your profile and disclosures next.');
      navigate('/dashboard');
    } catch (err: any) {
      toast.error(err.message || 'Registration failed');
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 py-10 px-4">
      <SeoHead
        title="Register Your Pharmacy | PharmaWeb"
        description="Create your PharmaWeb account to get started with the ₹3,000 One-Time Package or ₹499/month subscription."
        path="/register"
        noindex
      />
      <div className="max-w-2xl mx-auto">
        <div className="text-center mb-8">
          <Link to="/" className="inline-block mb-4">
            <BrandLogo variant="main" className="h-24 w-auto mx-auto" />
          </Link>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-brand-950">Register Your Pharmacy</h1>
          <p className="text-sm text-slate-600 mt-1">Choose your package and launch your dedicated pharmacy workspace.</p>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="bg-white rounded-3xl border border-slate-200 shadow-card p-6 sm:p-8 space-y-6">
          {/* Package picker */}
          <div className="grid sm:grid-cols-2 gap-3">
            {[
              {
                value: 'monthly_subscription' as const,
                title: 'PharmaWeb Subscription',
                price: '₹499 / month',
                sub: 'Managed site + inventory + GST billing + 3 staff',
              },
              {
                value: 'one_time_website' as const,
                title: 'One-Time Website',
                price: '₹3,000 one-time',
                sub: 'Static source ZIP + QR code + self-host guide',
              },
            ].map((p) => {
              const active = selectedPlan === p.value;
              return (
                <button
                  type="button"
                  key={p.value}
                  onClick={() => setValue('product_type', p.value)}
                  className={`text-left p-4 rounded-2xl border-2 transition-all ${
                    active
                      ? 'border-brand-600 bg-brand-50/60'
                      : 'border-slate-200 hover:border-slate-300 bg-white'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-bold text-brand-950">{p.title}</span>
                    {active && <CheckCircle2 className="h-4 w-4 text-brand-600" />}
                  </div>
                  <p className="text-lg font-extrabold text-brand-700 mt-1 tabular-nums">{p.price}</p>
                  <p className="text-xs text-slate-500 mt-1">{p.sub}</p>
                </button>
              );
            })}
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <Input label="Pharmacy Name" placeholder="e.g. Shakti Medical Store" {...register('pharmacy_name')} error={errors.pharmacy_name?.message} />
            <Input label="Owner Full Name" placeholder="Full name" {...register('owner_name')} error={errors.owner_name?.message} />
            <Input label="Email Address" type="email" inputMode="email" autoComplete="email" placeholder="owner@pharmacy.in" {...register('email')} error={errors.email?.message} />
            <Input label="Phone Number" type="tel" inputMode="tel" autoComplete="tel" placeholder="+91 98765 43210" {...register('phone')} error={errors.phone?.message} />
            <Input label="City" placeholder="Lucknow" {...register('city')} error={errors.city?.message} />
            <Input label="State" placeholder="Uttar Pradesh" {...register('state')} error={errors.state?.message} />
          </div>
          <Input label="Password" type="password" placeholder="Minimum 8 characters" {...register('password')} error={errors.password?.message} />

          <Button type="submit" size="lg" loading={isSubmitting} className="w-full">
            Create Pharmacy Account <ArrowRight className="h-4 w-4" />
          </Button>
          <p className="text-xs text-center text-slate-500">
            By registering, you agree to our{' '}
            <Link to="/terms" className="underline hover:text-brand-700">Terms of Service</Link> and{' '}
            <Link to="/privacy" className="underline hover:text-brand-700">Privacy Policy</Link>.
          </p>
        </form>

        <p className="text-center text-sm text-slate-600 mt-6">
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-brand-700 hover:underline">
            Sign in here
          </Link>
        </p>
      </div>
    </div>
  );
}
