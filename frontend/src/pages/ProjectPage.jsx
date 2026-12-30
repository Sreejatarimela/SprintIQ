import { useState, useEffect } from "react";
import { useParams, useNavigate, Link } from "react-router-dom";
import client from "../api/client";
import { useAuth } from "../context/AuthContext";
import Navbar from "../components/Navbar";
import KanbanBoard from "../components/KanbanBoard";
import { ArrowLeft, UserPlus, Trash2, Plus } from "lucide-react";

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
    </div>
  );
}
