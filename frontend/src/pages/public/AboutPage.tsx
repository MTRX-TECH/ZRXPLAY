import { Link } from "react-router-dom";
import { PublicLayout } from "../../layouts/PublicLayout";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";

export function AboutPage() {
  return (
    <PublicLayout>
      <article className="mx-auto max-w-4xl px-4 py-14 sm:px-6 space-y-8">
        <div className="text-center space-y-4">
          <img
            src="/zrxplay-logo.jpg"
            alt="ZRXPLAY Official Logo — MTRX TECH"
            className="mx-auto h-28 w-auto rounded-2xl border border-slate-200 bg-black p-2 shadow-md sm:h-36"
          />
          <h1 className="text-3xl font-black tracking-tight text-slate-900 sm:text-4xl">
            About ZRXPLAY
          </h1>
          <p className="text-sm font-bold uppercase tracking-widest text-indigo-600">
            HOST. PLAY. COMPETE.
          </p>
        </div>

        <Card className="p-6 sm:p-8 space-y-4 text-slate-700 leading-relaxed">
          <p>
            <strong>ZRXPLAY</strong> is an original real-time multiplayer quiz gaming and{" "}
            <strong>gamified learning platform</strong> built for classrooms, corporate training,
            and live trivia events. Designed as a zero-friction{" "}
            <strong>no-app-download trivia game</strong>, ZRXPLAY lets Hosts project full
            questions and live leaderboards while players join instantly in any browser using a{" "}
            <strong>6-digit game PIN</strong>—with no player accounts required.
          </p>
          <p>
            Powered by one shared, server-authoritative quiz engine, ZRXPLAY features{" "}
            <strong>10 playable game modes</strong> (including Treasure Rush, Battle Arena, Speed
            Circuit, Tower Guardians, Empire Builder, Mystery Escape, Survival Challenge, Space
            Expedition, Last Player Standing, and Team Quest), a built-in{" "}
            <strong>bulk question importer</strong> (`.txt` and copy-paste), and the original 2D
            vector <strong>ZRXPLAY Avatar Studio</strong>.
          </p>

          <div className="flex flex-wrap gap-3 pt-2">
            <Link to="/join">
              <Button>Join Game with PIN</Button>
            </Link>
            <Link to="/register">
              <Button variant="secondary">Create Host Account</Button>
            </Link>
          </div>
        </Card>

        <section aria-label="Frequently Asked Questions" className="space-y-3">
          <h2 className="text-xl font-extrabold text-slate-900">Quick Answers</h2>
          <Card className="p-5 space-y-3 text-sm text-slate-700">
            <div>
              <h3 className="font-bold text-slate-900">Who developed ZRXPLAY?</h3>
              <p>
                ZRXPLAY was created and engineered by <strong>MARAPATHRAN V</strong> (also known
                as <strong>marapathran</strong>), founder of <strong>MTRX TECH</strong>.
              </p>
            </div>
            <div>
              <h3 className="font-bold text-slate-900">
                How does ZRXPLAY protect player privacy and prevent cheating?
              </h3>
              <p>
                Players never need an email or account to join, and the backend strictly separates
                Host and Player payloads—players only see option codes (`A`–`F`) and their own
                personal game state while the server handles all scoring.
              </p>
            </div>
          </Card>
        </section>

        <p className="pt-4 text-center text-sm font-bold tracking-wide text-slate-800">
          developed by MARAPATHRAN V (founder of MTRX TECH)
        </p>
      </article>
    </PublicLayout>
  );
}
