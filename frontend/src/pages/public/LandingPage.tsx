import { Link } from "react-router-dom";
import {
  Zap,
  ShieldAlert,
  Flag,
  Castle,
  Factory,
  KeyRound,
  Tent,
  Rocket,
  HeartPulse,
  Users,
  ArrowRight,
  CheckCircle2,
} from "lucide-react";
import { PublicLayout } from "../../layouts/PublicLayout";
import { Button } from "../../components/ui/Button";
import { Card } from "../../components/ui/Card";

const ARCHETYPES = [
  {
    name: "Luck & Speed — Treasure Rush",
    icon: Zap,
    desc: "Unlock 3 hidden chests with rarities & multipliers, lucky streaks, gold protection, and jackpot rounds.",
  },
  {
    name: "Sabotage — Battle Arena",
    icon: ShieldAlert,
    desc: "Deploy attack & defense cards, shields, counterattacks, resource steals, and team alliances.",
  },
  {
    name: "Race — Speed Circuit",
    icon: Flag,
    desc: "Choose tracks, trigger pit-stop nitro boosts, dodge obstacles, and hit 2x final-lap speed.",
  },
  {
    name: "Strategy / Defense — Tower Guardians",
    icon: Castle,
    desc: "Build Pulse, Frost, Laser & Cannon towers, defeat Boss waves, and trigger Overcharge abilities.",
  },
  {
    name: "Economy / Idle — Empire Builder",
    icon: Factory,
    desc: "Run a Café, Factory, or Tech Hub—upgrade production, expand branches, invest, and unlock achievements.",
  },
  {
    name: "Mystery Escape",
    icon: KeyRound,
    desc: "Collect clues from correct answers to crack secret codes and unlock all 4 rooms before time runs out.",
  },
  {
    name: "Survival Challenge",
    icon: Tent,
    desc: "Gather food and materials, upgrade shelter, and endure dynamic weather events across survival days.",
  },
  {
    name: "Space Expedition",
    icon: Rocket,
    desc: "Earn fuel and research points to warp across planets, scan anomalies, and complete space missions.",
  },
  {
    name: "Last Player Standing",
    icon: HeartPulse,
    desc: "Protect your 3 lives with shields, survive sudden-death rounds, and use comeback tokens to revive.",
  },
  {
    name: "Team Quest",
    icon: Users,
    desc: "Join Crimson, Cobalt, or Emerald squads to gather shared resources and complete cooperative quests.",
  },
];

export function LandingPage() {
  return (
    <PublicLayout>
      <section className="bg-slate-900 text-white py-20 px-4 sm:px-6">
        <div className="mx-auto max-w-5xl text-center">
          <img
            src="/zrxplay-logo.jpg"
            alt="ZRXPLAY — HOST. PLAY. COMPETE."
            className="mx-auto mb-6 h-28 w-auto rounded-2xl border border-slate-800 bg-black p-2 shadow-xl sm:h-36"
          />
          <div className="inline-flex items-center gap-2 rounded-full border border-indigo-500/40 bg-indigo-500/10 px-4 py-1 text-xs font-bold tracking-widest uppercase text-indigo-300 mb-4">
            MTRX TECH PRESENTS
          </div>
          <h1 className="text-4xl font-black tracking-tight sm:text-6xl">
            HOST. PLAY. COMPETE.
          </h1>
          <p className="mx-auto mt-5 max-w-2xl text-lg text-slate-300">
            ZRXPLAY is a real-time multiplayer quiz gaming platform. Hosts project questions and
            live leaderboards while players compete on their own devices using fast option-code
            controls across five distinct game modes.
          </p>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-4">
            <Link to="/join">
              <Button size="lg" className="px-8">
                Join Game with PIN
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <Link to="/register">
              <Button
                size="lg"
                variant="ghost"
                className="bg-slate-800 text-white border border-slate-700 hover:bg-slate-700 hover:text-white"
              >
                Create Host Account
              </Button>
            </Link>
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6">
        <div className="text-center mb-12">
          <h2 className="text-2xl font-bold text-slate-900 sm:text-3xl">
            One Quiz Engine. Ten Playable Archetypes.
          </h2>
          <p className="mt-2 text-slate-600">
            Select any game archetype when opening a room—every mode is powered by server-authoritative scoring.
          </p>
        </div>

        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {ARCHETYPES.map((mode) => {
            const Icon = mode.icon;
            return (
              <Card key={mode.name} className="flex flex-col gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="text-lg font-bold text-slate-900">{mode.name}</h3>
                <p className="text-sm text-slate-600 leading-relaxed">{mode.desc}</p>
              </Card>
            );
          })}
          <Card className="flex flex-col justify-between bg-slate-900 text-white border-slate-800">
            <div>
              <h3 className="text-lg font-bold">Zero-Friction Guest Play</h3>
              <ul className="mt-3 space-y-2 text-sm text-slate-300">
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
                  No player accounts or emails required
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
                  6-digit PIN entry on any mobile browser
                </li>
                <li className="flex items-center gap-2">
                  <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
                  Strict Host/Player data isolation
                </li>
              </ul>
            </div>
            <Link to="/join" className="mt-6">
              <Button className="w-full">Enter 6-Digit PIN</Button>
            </Link>
          </Card>
        </div>
      </section>
      <section className="border-t border-slate-200 bg-white py-14 px-4 sm:px-6">
        <div className="mx-auto max-w-5xl space-y-6">
          <div className="text-center">
            <h2 className="text-2xl font-bold text-slate-900">
              Built for Interactive Classrooms, Live Trivia &amp; Gamified Learning
            </h2>
            <p className="mt-2 text-sm text-slate-600">
              Online quiz maker with bulk question import, custom 2D avatars, real-time
              leaderboards, and instant 6-digit PIN browser joining—created by{" "}
              <strong>MARAPATHRAN V</strong> (<strong>MTRX TECH</strong>).
            </p>
          </div>
          <div className="grid gap-4 sm:grid-cols-3 text-sm">
            <Card>
              <h3 className="font-bold text-slate-900">What is ZRXPLAY?</h3>
              <p className="mt-1 text-slate-600">
                A real-time multiplayer quiz game platform with 10 playable modes and strict
                Host/Player screen separation.
              </p>
            </Card>
            <Card>
              <h3 className="font-bold text-slate-900">No App Download Required</h3>
              <p className="mt-1 text-slate-600">
                Students and players join in seconds from any mobile or desktop browser using a
                6-digit game PIN.
              </p>
            </Card>
            <Card>
              <h3 className="font-bold text-slate-900">Who Created ZRXPLAY?</h3>
              <p className="mt-1 text-slate-600">
                Developed by <strong>MARAPATHRAN V</strong>, founder of <strong>MTRX TECH</strong>.{" "}
                <Link to="/about" className="text-indigo-600 font-semibold hover:underline">
                  Read more
                </Link>
              </p>
            </Card>
          </div>
        </div>
      </section>
    </PublicLayout>
  );
}
