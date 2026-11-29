"use client";

import { useState, useCallback } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { admin } from "@/lib/api";
import { ApiClientError } from "@/lib/api";
import { useAuth } from "@/contexts/auth";
import { useToast } from "@/components/ui/toast";
import { LoadingSpinner } from "@/components/ui/loading-spinner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { AlertCircle, Search, Users, ChevronLeft, ChevronRight } from "@/components/icons";
import { formatDate } from "@/lib/utils";
import type { AdminUser } from "@/types";
import { cn } from "@/lib/utils";

const PER_PAGE = 20;

function roleBadge(role: AdminUser["role"]) {
  return role === "admin" ? (
    <Badge variant="blue">Admin</Badge>
  ) : (
    <Badge variant="slate">Consumer</Badge>
  );
}

function statusBadge(status: AdminUser["status"]) {
  return status === "active" ? (
    <Badge variant="green">Active</Badge>
  ) : (
    <Badge variant="red">Disabled</Badge>
  );
}

function UserRow({
  user,
  isSelf,
  onRoleChange,
  onStatusToggle,
  isPending,
}: {
  user: AdminUser;
  isSelf: boolean;
  onRoleChange: (role: "consumer" | "admin") => void;
  onStatusToggle: () => void;
  isPending: boolean;
}) {
  return (
    <tr className={cn("border-b border-slate-100 last:border-0", isSelf && "bg-[#EEF2FF]/20")}>
      <td className="py-3 pl-4 pr-3">
        <div className="flex flex-col">
          <span className="text-sm font-medium text-slate-900 flex items-center gap-1.5">
            {user.display_name}
            {isSelf && (
              <span className="text-[10px] font-semibold text-[#3730A3] bg-[#EEF2FF] px-1.5 py-0.5 rounded">
                You
              </span>
            )}
          </span>
          <span className="text-xs text-slate-500">{user.email}</span>
        </div>
      </td>
      <td className="py-3 px-3 text-center">{roleBadge(user.role)}</td>
      <td className="py-3 px-3 text-center">{statusBadge(user.status)}</td>
      <td className="py-3 px-3 text-center text-sm text-slate-600">{user.cases_count}</td>
      <td className="py-3 px-3 text-sm text-slate-500 hidden md:table-cell">
        {formatDate(user.created_at)}
      </td>
      <td className="py-3 pl-3 pr-4">
        <div className="flex items-center justify-end gap-2">
          {isPending ? (
            <LoadingSpinner size="sm" />
          ) : (
            <>
              <select
                value={user.role}
                onChange={(e) => onRoleChange(e.target.value as "consumer" | "admin")}
                disabled={isSelf}
                className={cn(
                  "text-xs border border-slate-200 rounded-md px-2 py-1.5 bg-white text-slate-700",
                  "focus:outline-none focus:ring-2 focus:ring-[#3730A3] focus:border-[#3730A3]",
                  "disabled:opacity-40 disabled:cursor-not-allowed",
                )}
                aria-label="Change role"
              >
                <option value="consumer">Consumer</option>
                <option value="admin">Admin</option>
              </select>
              <Button
                variant={user.status === "active" ? "outline" : "secondary"}
                size="sm"
                onClick={onStatusToggle}
                disabled={isSelf}
                className={cn(
                  "text-xs",
                  user.status === "active"
                    ? "text-red-600 border-red-200 hover:bg-red-50"
                    : "text-green-700",
                )}
              >
                {user.status === "active" ? "Disable" : "Enable"}
              </Button>
            </>
          )}
        </div>
      </td>
    </tr>
  );
}

export default function AdminUsersPage() {
  const { user: currentUser } = useAuth();
  const toast = useToast();
  const queryClient = useQueryClient();

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [roleFilter, setRoleFilter] = useState<"" | "consumer" | "admin">("");
  const [statusFilter, setStatusFilter] = useState<"" | "active" | "disabled">("");
  const [pendingUserId, setPendingUserId] = useState<string | null>(null);

  // Debounce search
  const handleSearch = useCallback((val: string) => {
    setSearch(val);
    const t = setTimeout(() => {
      setDebouncedSearch(val);
      setPage(1);
    }, 350);
    return () => clearTimeout(t);
  }, []);

  const { data, isLoading, error } = useQuery({
    queryKey: ["admin", "users", page, debouncedSearch, roleFilter, statusFilter],
    queryFn: () =>
      admin.users.list({
        page,
        per_page: PER_PAGE,
        search: debouncedSearch || undefined,
        role: roleFilter || undefined,
        status: statusFilter || undefined,
      }),
  });

  const updateMutation = useMutation({
    mutationFn: ({
      userId,
      data,
    }: {
      userId: string;
      data: { role?: "consumer" | "admin"; status?: "active" | "disabled" };
    }) => admin.users.update(userId, data),
    onMutate: ({ userId }) => setPendingUserId(userId),
    onSettled: () => setPendingUserId(null),
    onSuccess: (updated) => {
      queryClient.invalidateQueries({ queryKey: ["admin", "users"] });
      queryClient.invalidateQueries({ queryKey: ["admin", "overview"] });
      toast.success(`Updated ${updated.display_name}.`);
    },
    onError: (err) => {
      const msg =
        err instanceof ApiClientError ? err.message : "Failed to update user.";
      toast.error(msg);
    },
  });

  const users = data?.items ?? [];
  const total = data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PER_PAGE));

  return (
    <div className="p-6 lg:p-8 max-w-6xl mx-auto w-full">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900 flex items-center gap-2">
            <Users size={22} className="text-slate-400" />
            Users
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Manage roles and account status.{" "}
            {total > 0 && <span className="font-medium text-slate-700">{total} total</span>}
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-5">
        <div className="relative flex-1 min-w-48">
          <Search
            size={15}
            className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 pointer-events-none"
          />
          <input
            type="text"
            value={search}
            onChange={(e) => handleSearch(e.target.value)}
            placeholder="Search by name or email…"
            className="flex h-10 w-full rounded-lg border border-slate-200 bg-white pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-[#3730A3] focus:border-[#3730A3]"
          />
        </div>
        <select
          value={roleFilter}
          onChange={(e) => { setRoleFilter(e.target.value as typeof roleFilter); setPage(1); }}
          className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-[#3730A3]"
        >
          <option value="">All roles</option>
          <option value="consumer">Consumer</option>
          <option value="admin">Admin</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => { setStatusFilter(e.target.value as typeof statusFilter); setPage(1); }}
          className="h-10 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-[#3730A3]"
        >
          <option value="">All statuses</option>
          <option value="active">Active</option>
          <option value="disabled">Disabled</option>
        </select>
      </div>

      {/* Table */}
      <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
        {isLoading ? (
          <div className="flex items-center justify-center py-20">
            <LoadingSpinner size="lg" />
          </div>
        ) : error ? (
          <div className="p-6 flex items-center gap-3 text-red-700">
            <AlertCircle size={18} className="text-red-500 shrink-0" />
            <p className="text-sm">Failed to load users. Please try again.</p>
          </div>
        ) : users.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-16 text-center">
            <Users size={28} className="text-slate-300 mb-3" />
            <p className="text-sm text-slate-500">No users match your filters.</p>
          </div>
        ) : (
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-slate-100 bg-slate-50">
                <th className="py-3 pl-4 pr-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">
                  User
                </th>
                <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide text-center">
                  Role
                </th>
                <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide text-center">
                  Status
                </th>
                <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide text-center">
                  Cases
                </th>
                <th className="py-3 px-3 text-xs font-semibold text-slate-500 uppercase tracking-wide hidden md:table-cell">
                  Joined
                </th>
                <th className="py-3 pl-3 pr-4 text-xs font-semibold text-slate-500 uppercase tracking-wide text-right">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody>
              {users.map((u) => (
                <UserRow
                  key={u.id}
                  user={u}
                  isSelf={u.id === currentUser?.id}
                  isPending={pendingUserId === u.id}
                  onRoleChange={(role) =>
                    updateMutation.mutate({ userId: u.id, data: { role } })
                  }
                  onStatusToggle={() =>
                    updateMutation.mutate({
                      userId: u.id,
                      data: { status: u.status === "active" ? "disabled" : "active" },
                    })
                  }
                />
              ))}
            </tbody>
          </table>
        )}
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between mt-4">
          <p className="text-sm text-slate-500">
            Page {page} of {totalPages} · {total} users
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
            >
              <ChevronLeft size={15} />
              Prev
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
            >
              Next
              <ChevronRight size={15} />
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

