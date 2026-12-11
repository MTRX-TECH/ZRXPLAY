import React, { useEffect, useState } from "react";
import { Plus, Copy, Archive, Trash2, CheckCircle, ArrowUp, ArrowDown, FileUp } from "lucide-react";
import { HostLayout } from "../../layouts/HostLayout";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { Input } from "../../components/ui/Input";
import { Badge } from "../../components/ui/Badge";
import { api, ApiError } from "../../services/api";
import { Quiz } from "../../types";

export function QuizStudioPage() {
  const [quizzes, setQuizzes] = useState<Quiz[]>([]);
  const [selectedQuiz, setSelectedQuiz] = useState<Quiz | null>(null);
  const [search, setSearch] = useState("");
  const [newTitle, setNewTitle] = useState("");
  const [newSubject, setNewSubject] = useState("General");
  const [error, setError] = useState("");

  // New question form
  const [qType, setQType] = useState<"multiple_choice" | "true_false">("multiple_choice");
  const [qText, setQText] = useState("");
  const [qTimer, setQTimer] = useState(20);
  const [qExplanation, setQExplanation] = useState("");
  const [optA, setOptA] = useState("");
  const [optB, setOptB] = useState("");
  const [optC, setOptC] = useState("");
  const [optD, setOptD] = useState("");
  const [correctCode, setCorrectCode] = useState("A");

  // Bulk text / .txt import
  const [importText, setImportText] = useState("");
  const [importSuccess, setImportSuccess] = useState("");

  const loadQuizzes = async () => {
    const list = await api.get<Quiz[]>(
      `/quizzes${search ? `?search=${encodeURIComponent(search)}` : ""}`
    );
    setQuizzes(list);
  };

  const loadQuizDetail = async (id: string) => {
    const full = await api.get<Quiz>(`/quizzes/${id}`);
    setSelectedQuiz(full);
  };

  useEffect(() => {
    loadQuizzes();
  }, [search]);

  const handleCreateQuiz = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (newTitle.trim().length < 2) return;
    try {
      const created = await api.post<Quiz>("/quizzes", {
        title: newTitle.trim(),
        subject: newSubject.trim() || "General",
      });
      setNewTitle("");
      await loadQuizzes();
      setSelectedQuiz(created);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create quiz.");
    }
  };

  const handleAddQuestion = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedQuiz) return;
    setError("");
    const options =
      qType === "true_false"
        ? [
            { option_code: "A", option_text: optA || "True", is_correct: correctCode === "A" },
            { option_code: "B", option_text: optB || "False", is_correct: correctCode === "B" },
          ]
        : [
            { option_code: "A", option_text: optA, is_correct: correctCode === "A" },
            { option_code: "B", option_text: optB, is_correct: correctCode === "B" },
            ...(optC.trim()
              ? [{ option_code: "C", option_text: optC, is_correct: correctCode === "C" }]
              : []),
            ...(optD.trim()
              ? [{ option_code: "D", option_text: optD, is_correct: correctCode === "D" }]
              : []),
          ];

    try {
      const updated = await api.post<Quiz>(`/quizzes/${selectedQuiz.id}/questions`, {
        question_type: qType,
        question_text: qText,
        explanation: qExplanation || null,
        timer_seconds: qTimer,
        points: 1000,
        options,
      });
      setSelectedQuiz(updated);
      setQText("");
      setQExplanation("");
      setOptA("");
      setOptB("");
      setOptC("");
      setOptD("");
      setCorrectCode("A");
      loadQuizzes();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to add question.");
    }
  };

  const handleAction = async (action: "publish" | "duplicate" | "archive" | "delete") => {
    if (!selectedQuiz) return;
    setError("");
    try {
      if (action === "delete") {
        await api.delete(`/quizzes/${selectedQuiz.id}`);
        setSelectedQuiz(null);
      } else {
        const res = await api.post<Quiz>(`/quizzes/${selectedQuiz.id}/${action}`);
        setSelectedQuiz(res);
      }
      await loadQuizzes();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : `Action ${action} failed.`);
    }
  };

  const moveQuestion = async (index: number, dir: -1 | 1) => {
    if (!selectedQuiz?.questions) return;
    const list = [...selectedQuiz.questions];
    const target = index + dir;
    if (target < 0 || target >= list.length) return;
    [list[index], list[target]] = [list[target], list[index]];
    const updated = await api.post<Quiz>(`/quizzes/${selectedQuiz.id}/questions/reorder`, {
      question_ids: list.map((q) => q.id),
    });
    setSelectedQuiz(updated);
  };

  const removeQuestion = async (qid: string) => {
    const updated = await api.delete<Quiz>(`/questions/${qid}`);
    setSelectedQuiz(updated);
    loadQuizzes();
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const text = await file.text();
    setImportText(text);
  };

  const handleBulkImport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedQuiz || !importText.trim()) return;
    setError("");
    setImportSuccess("");
    try {
      const updated = await api.post<Quiz & { imported_count?: number }>(
        `/quizzes/${selectedQuiz.id}/questions/import-text`,
        { raw_text: importText }
      );
      setSelectedQuiz(updated);
      setImportSuccess(`Successfully analyzed & imported ${updated.imported_count ?? 0} questions.`);
      setImportText("");
      loadQuizzes();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to parse and import questions.");
    }
  };

  return (
    <HostLayout>
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Left: Quiz List & Create */}
        <div className="space-y-4">
          <Card>
            <h2 className="text-base font-bold text-slate-900 mb-3">New Quiz</h2>
            <form onSubmit={handleCreateQuiz} className="space-y-3">
              <Input
                placeholder="Quiz title..."
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                required
              />
              <Input
                placeholder="Subject (e.g. Computer Science)"
                value={newSubject}
                onChange={(e) => setNewSubject(e.target.value)}
              />
              <Button type="submit" className="w-full">
                <Plus className="h-4 w-4" />
                Create Quiz
              </Button>
            </form>
          </Card>

          <Card>
            <Input
              placeholder="Search your quizzes..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="mb-3"
            />
            <div className="space-y-2 max-h-[420px] overflow-y-auto">
              {quizzes.map((q) => (
                <button
                  key={q.id}
                  onClick={() => loadQuizDetail(q.id)}
                  className={`w-full rounded-lg border p-3 text-left transition-colors ${
                    selectedQuiz?.id === q.id
                      ? "border-indigo-600 bg-indigo-50"
                      : "border-slate-200 hover:bg-slate-50"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-sm text-slate-900 truncate">{q.title}</span>
                    <Badge tone={q.status === "published" ? "emerald" : "slate"}>
                      {q.status}
                    </Badge>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    {q.question_count} questions • v{q.current_version_number}
                  </p>
                </button>
              ))}
            </div>
          </Card>
        </div>

        {/* Right: Selected Quiz Editor */}
        <div className="lg:col-span-2 space-y-6">
          {error && (
            <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700">
              {error}
            </div>
          )}

          {!selectedQuiz ? (
            <Card className="p-12 text-center">
              <h2 className="text-lg font-bold text-slate-800">Quiz Studio</h2>
              <p className="mt-1 text-sm text-slate-500">
                Select a quiz on the left or create a new one to start adding questions.
              </p>
            </Card>
          ) : (
            <>
              <Card>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <h1 className="text-xl font-extrabold text-slate-900">
                        {selectedQuiz.title}
                      </h1>
                      <Badge tone={selectedQuiz.status === "published" ? "emerald" : "slate"}>
                        {selectedQuiz.status}
                      </Badge>
                    </div>
                    <p className="text-xs text-slate-500 mt-1">
                      Subject: {selectedQuiz.subject} • Snapshot v
                      {selectedQuiz.current_version_number}
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" variant="success" onClick={() => handleAction("publish")}>
                      <CheckCircle className="h-3.5 w-3.5" />
                      Publish
                    </Button>
                    <Button size="sm" variant="secondary" onClick={() => handleAction("duplicate")}>
                      <Copy className="h-3.5 w-3.5" />
                      Duplicate
                    </Button>
                    <Button size="sm" variant="secondary" onClick={() => handleAction("archive")}>
                      <Archive className="h-3.5 w-3.5" />
                      Archive
                    </Button>
                    <Button size="sm" variant="danger" onClick={() => handleAction("delete")}>
                      <Trash2 className="h-3.5 w-3.5" />
                      Delete
                    </Button>
                  </div>
                </div>
              </Card>

              <Card>
                <h2 className="text-base font-bold text-slate-900 mb-3">
                  Questions ({selectedQuiz.questions?.length || 0})
                </h2>
                <div className="space-y-3">
                  {(selectedQuiz.questions || []).map((q, idx) => (
                    <div
                      key={q.id}
                      className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-2"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <p className="font-bold text-sm text-slate-900">
                          Q{idx + 1}. {q.question_text}
                        </p>
                        <div className="flex items-center gap-1 shrink-0">
                          <button
                            onClick={() => moveQuestion(idx, -1)}
                            className="p-1 text-slate-500 hover:text-slate-900"
                            title="Move up"
                          >
                            <ArrowUp className="h-4 w-4" />
                          </button>
                          <button
                            onClick={() => moveQuestion(idx, 1)}
                            className="p-1 text-slate-500 hover:text-slate-900"
                            title="Move down"
                          >
                            <ArrowDown className="h-4 w-4" />
                          </button>
                          <button
                            onClick={() => removeQuestion(q.id)}
                            className="p-1 text-rose-500 hover:text-rose-700"
                            title="Delete question"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      </div>
                      <div className="grid gap-1.5 sm:grid-cols-2 text-xs">
                        {q.options.map((o) => (
                          <div
                            key={o.option_code}
                            className={`rounded px-2.5 py-1.5 border ${
                              o.is_correct
                                ? "border-emerald-300 bg-emerald-50 font-semibold text-emerald-900"
                                : "border-slate-200 bg-white text-slate-700"
                            }`}
                          >
                            <strong>{o.option_code}:</strong> {o.option_text}
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </Card>

              <Card>
                <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
                  <div>
                    <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                      <FileUp className="h-4 w-4 text-indigo-600" />
                      Bulk Import Questions (.txt or Copy-Paste)
                    </h2>
                    <p className="text-xs text-slate-500">
                      Paste numbered questions with option codes (A, B, C, D) and optional Answer: B lines.
                    </p>
                  </div>
                  <label className="cursor-pointer inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50">
                    Upload .txt File
                    <input
                      type="file"
                      accept=".txt,text/plain"
                      onChange={handleFileUpload}
                      className="hidden"
                    />
                  </label>
                </div>

                <form onSubmit={handleBulkImport} className="space-y-3">
                  <textarea
                    rows={6}
                    value={importText}
                    onChange={(e) => setImportText(e.target.value)}
                    placeholder={`1. Which language is used for Android?\nA. Python\nB. Kotlin\nC. SQL\nD. HTML\nAnswer: B`}
                    className="w-full rounded-lg border border-slate-300 bg-slate-50 p-3 font-mono text-xs text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                  />
                  {importSuccess && (
                    <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-700">
                      {importSuccess}
                    </div>
                  )}
                  <Button type="submit" variant="secondary" disabled={!importText.trim()}>
                    Analyze &amp; Import Questions
                  </Button>
                </form>
              </Card>

              <Card>
                <h2 className="text-base font-bold text-slate-900 mb-4">Add Question</h2>
                <form onSubmit={handleAddQuestion} className="space-y-4">
                  <div className="grid gap-4 sm:grid-cols-3">
                    <div>
                      <label className="text-sm font-medium text-slate-700 block mb-1.5">
                        Type
                      </label>
                      <select
                        value={qType}
                        onChange={(e) => {
                          const v = e.target.value as "multiple_choice" | "true_false";
                          setQType(v);
                          if (v === "true_false" && !["A", "B"].includes(correctCode)) {
                            setCorrectCode("A");
                          }
                        }}
                        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm"
                      >
                        <option value="multiple_choice">Multiple Choice</option>
                        <option value="true_false">True / False</option>
                      </select>
                    </div>
                    <Input
                      label="Timer (seconds)"
                      type="number"
                      min={5}
                      max={300}
                      value={qTimer}
                      onChange={(e) => setQTimer(Number(e.target.value))}
                    />
                    <div>
                      <label className="text-sm font-medium text-slate-700 block mb-1.5">
                        Correct Option
                      </label>
                      <select
                        value={correctCode}
                        onChange={(e) => setCorrectCode(e.target.value)}
                        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2.5 text-sm font-semibold"
                      >
                        <option value="A">Option A</option>
                        <option value="B">Option B</option>
                        {qType === "multiple_choice" && (
                          <>
                            <option value="C">Option C</option>
                            <option value="D">Option D</option>
                          </>
                        )}
                      </select>
                    </div>
                  </div>

                  <Input
                    label="Question Text"
                    placeholder="Which language is primarily used to build Android applications?"
                    value={qText}
                    onChange={(e) => setQText(e.target.value)}
                    required
                  />

                  <div className="grid gap-3 sm:grid-cols-2">
                    <Input
                      label={qType === "true_false" ? "Option A (e.g. True)" : "Option A"}
                      value={optA}
                      onChange={(e) => setOptA(e.target.value)}
                      required={qType === "multiple_choice"}
                      placeholder={qType === "true_false" ? "True" : "Python"}
                    />
                    <Input
                      label={qType === "true_false" ? "Option B (e.g. False)" : "Option B"}
                      value={optB}
                      onChange={(e) => setOptB(e.target.value)}
                      required={qType === "multiple_choice"}
                      placeholder={qType === "true_false" ? "False" : "Kotlin"}
                    />
                    {qType === "multiple_choice" && (
                      <>
                        <Input
                          label="Option C (Optional)"
                          value={optC}
                          onChange={(e) => setOptC(e.target.value)}
                          placeholder="SQL"
                        />
                        <Input
                          label="Option D (Optional)"
                          value={optD}
                          onChange={(e) => setOptD(e.target.value)}
                          placeholder="HTML"
                        />
                      </>
                    )}
                  </div>

                  <Input
                    label="Explanation (Host-only, optional)"
                    value={qExplanation}
                    onChange={(e) => setQExplanation(e.target.value)}
                  />

                  <Button type="submit">Add Question to Quiz</Button>
                </form>
              </Card>
            </>
          )}
        </div>
      </div>
    </HostLayout>
  );
}
