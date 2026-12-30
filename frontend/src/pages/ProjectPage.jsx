import { useState, useEffect } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import client from "../api/client";
import { useAuth } from "../context/AuthContext";
import Navbar from "../components/Navbar";
import KanbanBoard from "../components/KanbanBoard";
import BacklogReviewModal from "../components/BacklogReviewModal";
import AiChatPanel from "../components/AiChatPanel";
import { ArrowLeft, UserPlus, Trash2, Plus, Sparkles, Search } from "lucide-react";

export default function ProjectPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [project, setProject] = useState(null);
  const [epics, setEpics] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [memberEmail, setMemberEmail] = useState("");
  const [epicTitle, setEpicTitle] = useState("");
  const [storyTitle, setStoryTitle] = useState("");
  const [selectedEpicId, setSelectedEpicId] = useState("");
  const [storyPriority, setStoryPriority] = useState("MEDIUM");

  const [aiDescription, setAiDescription] = useState("");
  const [aiLoading, setAiLoading] = useState(false);
  const [aiProposal, setAiProposal] = useState(null);

  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState(null);
  const [searching, setSearching] = useState(false);

  const loadData = async () => {
    try {
      const [projRes, backlogRes] = await Promise.all([
        client.get(`/api/projects/${id}`),
        client.get(`/api/projects/${id}/backlog`),
      ]);
      setProject(projRes.data);
      setEpics(backlogRes.data);
      if (backlogRes.data.length > 0 && !selectedEpicId) {
        setSelectedEpicId(backlogRes.data[0].id);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load project");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [id]);

  const isOwner = project?.members?.some(
    (m) => m.user_id === user?.id && m.role === "OWNER"
  );

  const handleAddMember = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await client.post(`/api/projects/${id}/members`, { email: memberEmail });
      setMemberEmail("");
      loadData();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to add member");
    }
  };

  const handleDeleteProject = async () => {
    if (!window.confirm("Delete this project and all its backlog items?")) return;
    try {
      await client.delete(`/api/projects/${id}`);
      navigate("/");
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to delete project");
    }
  };

  const handleCreateEpic = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const res = await client.post(`/api/projects/${id}/epics`, { title: epicTitle });
      setEpicTitle("");
      setSelectedEpicId(res.data.id);
      loadData();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to create epic");
    }
  };

  const handleCreateStory = async (e) => {
    e.preventDefault();
    if (!selectedEpicId) return;
    setError("");
    try {
      await client.post(`/api/projects/${id}/epics/${selectedEpicId}/stories`, {
        title: storyTitle,
        priority: storyPriority,
      });
      setStoryTitle("");
      loadData();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to create story");
    }
  };

  const handleStatusChange = async (type, itemId, status) => {
    const endpoint = type === "story" ? "stories" : "subtasks";
    await client.patch(`/api/projects/${id}/${endpoint}/${itemId}`, { status });
    loadData();
  };

  const handleAssigneeChange = async (type, itemId, assignee_id) => {
    const endpoint = type === "story" ? "stories" : "subtasks";
    await client.patch(`/api/projects/${id}/${endpoint}/${itemId}`, { assignee_id });
    loadData();
  };

  const handleDeleteItem = async (type, itemId) => {
    const endpoint = type === "story" ? "stories" : "subtasks";
    await client.delete(`/api/projects/${id}/${endpoint}/${itemId}`);
    loadData();
  };

  const handleGenerateBacklog = async (e) => {
    e.preventDefault();
    setError("");
    setAiLoading(true);
    try {
      const res = await client.post(`/api/projects/${id}/ai/generate-backlog`, {
        description: aiDescription,
      });
      setAiProposal(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "AI backlog generation failed");
    } finally {
      setAiLoading(false);
    }
  };

  const handleSaveApprovedBacklog = async (approvedPayload) => {
    await client.post(`/api/projects/${id}/ai/save-backlog`, approvedPayload);
    setAiProposal(null);
    setAiDescription("");
    loadData();
  };

  const handleSearchTasks = async (e) => {
    e.preventDefault();
    setError("");
    setSearching(true);
    try {
      const res = await client.get(`/api/projects/${id}/backlog/search`, {
        params: searchQuery.trim() ? { q: searchQuery.trim() } : {},
      });
      setSearchResults(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Search failed");
    } finally {
      setSearching(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50">
        <Navbar />
        <div className="p-8 text-sm text-slate-500">Loading project...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      <main className="max-w-7xl mx-auto px-6 py-6 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <Link
              to="/"
              className="inline-flex items-center gap-1 text-xs text-slate-500 hover:text-indigo-600 mb-1"
            >
              <ArrowLeft className="w-3.5 h-3.5" /> Back to Dashboard
            </Link>
            <h1 className="text-2xl font-bold text-slate-900">{project?.name}</h1>
            {project?.description && (
              <p className="text-sm text-slate-600 mt-0.5">{project.description}</p>
            )}
          </div>

          {isOwner && (
            <button
              onClick={handleDeleteProject}
              className="inline-flex items-center gap-1.5 text-sm text-red-600 hover:bg-red-50 border border-red-200 px-3 py-1.5 rounded-lg"
            >
              <Trash2 className="w-4 h-4" /> Delete Project
            </button>
          )}
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <form
            onSubmit={handleCreateEpic}
            className="bg-white rounded-xl border border-slate-200 p-4 flex gap-2 items-center"
          >
            <input
              type="text"
              required
              minLength={2}
              value={epicTitle}
              onChange={(e) => setEpicTitle(e.target.value)}
              placeholder="New Epic title..."
              className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
            <button
              type="submit"
              className="bg-slate-800 hover:bg-slate-900 text-white text-sm px-3 py-1.5 rounded-lg inline-flex items-center gap-1"
            >
              <Plus className="w-4 h-4" /> Epic
            </button>
          </form>

          <form
            onSubmit={handleCreateStory}
            className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap gap-2 items-center lg:col-span-2"
          >
            <select
              value={selectedEpicId}
              onChange={(e) => setSelectedEpicId(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
              disabled={epics.length === 0}
            >
              {epics.length === 0 ? (
                <option value="">Create an Epic first</option>
              ) : (
                epics.map((ep) => (
                  <option key={ep.id} value={ep.id}>
                    {ep.title}
                  </option>
                ))
              )}
            </select>
            <input
              type="text"
              required
              minLength={2}
              value={storyTitle}
              onChange={(e) => setStoryTitle(e.target.value)}
              placeholder="New Story title..."
              className="flex-1 min-w-[180px] rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              disabled={epics.length === 0}
            />
            <select
              value={storyPriority}
              onChange={(e) => setStoryPriority(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm bg-white"
            >
              <option value="LOW">Low</option>
              <option value="MEDIUM">Medium</option>
              <option value="HIGH">High</option>
            </select>
            <button
              type="submit"
              disabled={epics.length === 0}
              className="bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-sm px-3 py-1.5 rounded-lg inline-flex items-center gap-1"
            >
              <Plus className="w-4 h-4" /> Story
            </button>
          </form>
        </div>

        <section className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
          <h3 className="font-semibold text-sm text-slate-900 flex items-center gap-1.5">
            <Sparkles className="w-4 h-4 text-indigo-600" />
            AI Backlog Generator
          </h3>
          <form onSubmit={handleGenerateBacklog} className="flex flex-col sm:flex-row gap-2">
            <input
              type="text"
              required
              minLength={10}
              value={aiDescription}
              onChange={(e) => setAiDescription(e.target.value)}
              placeholder="Describe what you want to build (min 10 chars)..."
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              disabled={aiLoading}
              className="bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-sm font-medium px-4 py-2 rounded-lg inline-flex items-center justify-center gap-1.5"
            >
              <Sparkles className="w-4 h-4" />
              {aiLoading ? "Generating..." : "Generate Backlog"}
            </button>
          </form>
        </section>

        <AiChatPanel
          projectId={id}
          onReviewBacklog={setAiProposal}
          onStatusConfirmed={loadData}
        />

        <section className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
          <form onSubmit={handleSearchTasks} className="flex flex-wrap gap-2 items-center">
            <Search className="w-4 h-4 text-slate-400" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search project tasks (supports fuzzy matching)..."
              className="flex-1 min-w-[200px] rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
            <button
              type="submit"
              disabled={searching}
              className="bg-slate-800 hover:bg-slate-900 disabled:opacity-50 text-white text-sm px-3 py-1.5 rounded-lg"
            >
              {searching ? "Searching..." : "Search"}
            </button>
            {searchResults !== null && (
              <button
                type="button"
                onClick={() => {
                  setSearchResults(null);
                  setSearchQuery("");
                }}
                className="text-xs text-slate-500 hover:text-slate-800 px-2 py-1"
              >
                Clear
              </button>
            )}
          </form>

          {searchResults !== null && (
            <div className="space-y-1.5 pt-1">
              {searchResults.length === 0 ? (
                <p className="text-xs text-slate-500">No matching tasks found.</p>
              ) : (
                searchResults.map((item) => (
                  <div
                    key={`${item.task_type}-${item.task_id}`}
                    className="flex items-center justify-between text-xs bg-slate-50 border border-slate-200 rounded-lg px-3 py-2"
                  >
                    <div>
                      <span className="font-semibold text-slate-800">{item.title}</span>{" "}
                      <span className="text-slate-500">
                        ({item.task_type} in {item.epic_title})
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="px-2 py-0.5 rounded bg-slate-200 text-slate-700">
                        {item.status}
                      </span>
                      <span className="px-2 py-0.5 rounded bg-indigo-50 text-indigo-700">
                        {item.priority}
                      </span>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}
        </section>

        <KanbanBoard
          epics={epics}
          members={project?.members || []}
          onStatusChange={handleStatusChange}
          onAssigneeChange={handleAssigneeChange}
          onDelete={handleDeleteItem}
        />

        <section className="bg-white rounded-xl border border-slate-200 p-4 space-y-3">
          <h3 className="font-semibold text-sm text-slate-900">
            Project Members ({project?.members?.length || 0})
          </h3>
          <div className="flex flex-wrap gap-2">
            {project?.members?.map((m) => (
              <span
                key={m.id}
                className="text-xs bg-slate-100 text-slate-700 px-2.5 py-1 rounded-full border border-slate-200"
              >
                {m.user.name} ({m.role})
              </span>
            ))}
          </div>
          {isOwner && (
            <form onSubmit={handleAddMember} className="flex gap-2 max-w-md pt-2">
              <input
                type="email"
                required
                value={memberEmail}
                onChange={(e) => setMemberEmail(e.target.value)}
                placeholder="Add member by email..."
                className="flex-1 rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
              <button
                type="submit"
                className="bg-indigo-600 hover:bg-indigo-700 text-white text-sm px-3 py-1.5 rounded-lg inline-flex items-center gap-1"
              >
                <UserPlus className="w-4 h-4" /> Add
              </button>
            </form>
          )}
        </section>
      </main>

      {aiProposal && (
        <BacklogReviewModal
          proposal={aiProposal}
          onClose={() => setAiProposal(null)}
          onSave={handleSaveApprovedBacklog}
        />
      )}
    </div>
  );
}
