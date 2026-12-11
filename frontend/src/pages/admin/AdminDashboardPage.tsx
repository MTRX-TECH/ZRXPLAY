import { useEffect, useState } from "react";
import { Shield, Users, Activity, AlertTriangle } from "lucide-react";
import { HostLayout } from "../../layouts/HostLayout";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Badge } from "../../components/ui/Badge";
import { api } from "../../services/api";

interface AdminOverview {
  total_hosts: number;
  suspended_accounts: number;
  active_rooms: number;
  completed_sessions: number;
  total_guest_participations: number;
  total_quizzes: number;
  published_quizzes: number;
  open_reports: number;
}

interface AdminUser {
  id: string;
  email: string;
  role: string;
  status: string;
  display_name: string;
  organization?: string | null;
}

interface AuditEntry {
  id: string;
  actor_role: string;
  action: string;
  target_type?: string | null;
  created_at: string;
}

export function AdminDashboardPage() {
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [logs, setLogs] = useState<AuditEntry[]>([]);
  const [health, setHealth] = useState<{ status: string; database: string; redis: string } | null>(
    null
  );
  const [avatarAssets, setAvatarAssets] = useState<
    { asset_id: string; category: string; display_name: string; rarity: string; enabled: boolean; version: number }[]
  >([]);

  const loadData = async () => {
    const [ov, us, lg, hl, av] = await Promise.all([
      api.get<AdminOverview>("/admin/overview"),
      api.get<AdminUser[]>("/admin/users"),
      api.get<AuditEntry[]>("/admin/audit-logs?limit=25"),
      api.get<{ status: string; database: string; redis: string }>("/admin/system-health"),
      api.get<
        { asset_id: string; category: string; display_name: string; rarity: string; enabled: boolean; version: number }[]
      >("/admin/avatars/assets"),
    ]);
    setOverview(ov);
    setUsers(us);
    setLogs(lg);
    setHealth(hl);
    setAvatarAssets(av);
  };

  const toggleAssetEnabled = async (assetId: string, currentEnabled: boolean) => {
    await api.patch(`/admin/avatars/assets/${assetId}`, { enabled: !currentEnabled });
    loadData();
  };

  useEffect(() => {
    loadData();
  }, []);

  const toggleStatus = async (userId: string, currentStatus: string) => {
    const next = currentStatus === "suspended" ? "active" : "suspended";
    await api.patch(`/admin/users/${userId}/status`, { status: next });
    loadData();
  };

  return (
    <HostLayout>
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl font-extrabold text-slate-900 flex items-center gap-2">
              <Shield className="h-6 w-6 text-indigo-600" />
              MTRX TECH Super Admin Console
            </h1>
            <p className="text-sm text-slate-600">
              Platform-wide operational telemetry, user governance, and audit logs.
            </p>
          </div>
          {health && (
            <Badge tone={health.status === "healthy" ? "emerald" : "rose"}>
              System: {health.status} • DB: {health.database}
            </Badge>
          )}
        </div>

        {overview && (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card>
              <p className="text-xs font-semibold uppercase text-slate-500">Registered Hosts</p>
              <p className="mt-1 text-2xl font-extrabold">{overview.total_hosts}</p>
            </Card>
            <Card>
              <p className="text-xs font-semibold uppercase text-slate-500">Active Rooms</p>
              <p className="mt-1 text-2xl font-extrabold text-indigo-600">
                {overview.active_rooms}
              </p>
            </Card>
            <Card>
              <p className="text-xs font-semibold uppercase text-slate-500">
                Guest Participations
              </p>
              <p className="mt-1 text-2xl font-extrabold text-emerald-600">
                {overview.total_guest_participations}
              </p>
            </Card>
            <Card>
              <p className="text-xs font-semibold uppercase text-slate-500">Open Reports</p>
              <p className="mt-1 text-2xl font-extrabold text-amber-600">
                {overview.open_reports}
              </p>
            </Card>
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <h2 className="mb-4 flex items-center gap-2 text-base font-bold text-slate-900">
              <Users className="h-4 w-4 text-indigo-600" />
              Host Accounts
            </h2>
            <div className="space-y-2.5 max-h-96 overflow-y-auto">
              {users.map((u) => (
                <div
                  key={u.id}
                  className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 p-3"
                >
                  <div>
                    <p className="text-sm font-bold text-slate-900">
                      {u.display_name}{" "}
                      <Badge tone={u.role === "super_admin" ? "indigo" : "slate"}>{u.role}</Badge>
                    </p>
                    <p className="text-xs text-slate-500">{u.email}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge tone={u.status === "suspended" ? "rose" : "emerald"}>{u.status}</Badge>
                    {u.role !== "super_admin" && (
                      <Button
                        size="sm"
                        variant={u.status === "suspended" ? "success" : "danger"}
                        onClick={() => toggleStatus(u.id, u.status)}
                      >
                        {u.status === "suspended" ? "Reactivate" : "Suspend"}
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </Card>

          <Card>
            <h2 className="mb-4 flex items-center gap-2 text-base font-bold text-slate-900">
              <Activity className="h-4 w-4 text-indigo-600" />
              Recent Audit Logs
            </h2>
            <div className="space-y-2 max-h-96 overflow-y-auto">
              {logs.map((l) => (
                <div
                  key={l.id}
                  className="flex items-center justify-between rounded-lg border border-slate-100 px-3 py-2 text-xs"
                >
                  <div>
                    <span className="font-mono font-semibold text-slate-800">{l.action}</span>
                    <span className="ml-2 text-slate-500">({l.actor_role})</span>
                  </div>
                  <span className="text-slate-400">
                    {new Date(l.created_at).toLocaleTimeString()}
                  </span>
                </div>
              ))}
              {logs.length === 0 && (
                <p className="text-sm text-slate-500 flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4" />
                  No audit events recorded yet.
                </p>
              )}
            </div>
          </Card>
        </div>

        <Card>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-base font-bold text-slate-900">
              Avatar Studio Asset Catalog ({avatarAssets.length} assets)
            </h2>
          </div>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3 max-h-80 overflow-y-auto">
            {avatarAssets.map((a) => (
              <div
                key={a.asset_id}
                className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs"
              >
                <div>
                  <p className="font-bold text-slate-900">{a.display_name}</p>
                  <p className="text-slate-500">
                    {a.category} • {a.rarity} • v{a.version}
                  </p>
                </div>
                <Button
                  size="sm"
                  variant={a.enabled ? "secondary" : "success"}
                  onClick={() => toggleAssetEnabled(a.asset_id, a.enabled)}
                >
                  {a.enabled ? "Disable" : "Enable"}
                </Button>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </HostLayout>
  );
}
