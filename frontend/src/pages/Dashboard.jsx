import DashboardLayout from "../components/dashboard/DashboardLayout";
import NewProjectForm from "../components/dashboard/NewProjectForm";
import ProjectList from "../components/dashboard/ProjectList";
import WelcomeBanner from "../components/dashboard/WelcomeBanner";

export default function Dashboard() {
  return (
    <DashboardLayout>
      <WelcomeBanner />
      <div className="grid gap-6 xl:grid-cols-[0.9fr_1.1fr]">
        <NewProjectForm />
        <ProjectList />
      </div>
    </DashboardLayout>
  );
}
