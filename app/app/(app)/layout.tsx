import Shell from '@/components/Shell';
import { supabaseServer } from '@/lib/supabase/server';
export default async function AppLayout({ children }: { children: React.ReactNode }) {
  const sb = await supabaseServer(); const { data } = await sb.auth.getUser();
  return <Shell email={data.user?.email || ''}>{children}</Shell>;
}
