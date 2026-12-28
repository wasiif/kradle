import { createClient } from '@/lib/supabase/server';

export const dynamic = 'force-dynamic';

export default async function SupabaseCheckPage() {
  const supabase = await createClient();
  const { data: todos, error } = await supabase
    .from('todos')
    .select('id, title')
    .order('id', { ascending: true });

  return (
    <main className="mx-auto max-w-xl px-6 py-16">
      <h1 className="text-2xl font-semibold">Supabase connection check</h1>
      {error ? (
        <p role="alert" className="mt-6 text-red-600">
          Could not read todos: {error.message}
        </p>
      ) : (
        <ul className="mt-6 space-y-2">
          {(todos ?? []).map((todo) => (
            <li key={todo.id} className="rounded border px-4 py-2">
              #{todo.id}: {todo.title}
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
