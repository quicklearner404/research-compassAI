import { ArrowRight } from "lucide-react";

import { useAuth } from "../../context/AuthContext";

export default function Hero() {
  const { login } = useAuth();

  return (
    <section className="pt-8 text-center sm:pt-10 lg:pt-14">
      <div className="inline-flex items-center rounded-full border border-blue-200 bg-blue-50 px-4 py-1.5 text-sm font-medium text-blue-700">
        For final-year projects and theses
      </div>

      <h1 className="mt-5 text-4xl font-extrabold tracking-tight text-gray-900 sm:text-5xl lg:text-6xl">
        Your literature review,
        <br />
        with every citation real.
      </h1>

      <p className="mx-auto mt-4 max-w-2xl text-lg leading-8 text-gray-600 sm:text-xl">
        Search Semantic Scholar, OpenAlex and arXiv at once, keep a library for
        each project, and get answers that only cite papers you can open.
      </p>

      <button
        onClick={login}
        className="mt-8 inline-flex items-center rounded-xl bg-blue-600 px-6 py-3 text-lg font-semibold text-white transition hover:bg-blue-700"
      >
        Start your project
        <ArrowRight size={18} className="ml-2" />
      </button>
    </section>
  );
}
