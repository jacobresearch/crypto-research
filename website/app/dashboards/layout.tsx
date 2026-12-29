import CategorySidebar from "@/components/CategorySidebar";

export default function DashboardsLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="max-w-5xl mx-auto px-6 py-10 lg:py-16 lg:grid lg:grid-cols-[11rem_minmax(0,1fr)] lg:gap-12">
      <aside className="mb-10 lg:mb-0">
        <CategorySidebar />
      </aside>
      <div className="min-w-0">{children}</div>
    </div>
  );
}
