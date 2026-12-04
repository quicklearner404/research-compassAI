import { BookOpen, Search, ShieldCheck } from "lucide-react";

import FeatureCards from "../components/landing/FeatureCards";
import Hero from "../components/landing/Hero";
import Navbar from "../components/layout/Navbar";

const FEATURES = [
  {
    icon: Search,
    title: "Three databases, one search",
    description:
      "Results from Semantic Scholar, OpenAlex and arXiv, merged and ranked, with citation counts and open-access PDFs.",
  },
  {
    icon: BookOpen,
    title: "A library per project",
    description:
      "Save the papers that matter, keep notes on each one, and export BibTeX straight into your thesis.",
  },
  {
    icon: ShieldCheck,
    title: "Answers you can verify",
    description:
      "Every claim cites a paper from your library or search. Invented references and links are removed before you see them.",
  },
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />

      <div className="mx-auto max-w-7xl px-4 pb-16 sm:px-6 lg:px-8">
        <Hero />

        <div className="mt-14 grid grid-cols-1 gap-6 md:grid-cols-3">
          {FEATURES.map((feature) => (
            <FeatureCards key={feature.title} {...feature} />
          ))}
        </div>
      </div>
    </div>
  );
}
