import { useState } from "react";
import { Sparkles, X, Check, AlertCircle } from "lucide-react";

export default function BacklogReviewModal({ proposal, onClose, onSave }) {
  const [epics, setEpics] = useState(() =>
    proposal.epics.map((e) => ({
      ...e,
      selected: true,
      stories: e.stories.map((s) => ({ ...s, selected: true })),
    }))
  );
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const toggleEpic = (epicIdx) => {
    setEpics((prev) =>
      prev.map((e, i) => (i === epicIdx ? { ...e, selected: !e.selected } : e))
    );
  };

  const toggleStory = (epicIdx, storyIdx) => {
    setEpics((prev) =>
      prev.map((e, i) =>
        i === epicIdx
          ? {
              ...e,
              stories: e.stories.map((s, j) =>
                j === storyIdx ? { ...s, selected: !s.selected } : s
              ),
            }
          : e
      )
    );
  };

  const updateStoryTitle = (epicIdx, storyIdx, title) => {
    setEpics((prev) =>
      prev.map((e, i) =>
        i === epicIdx
          ? {
              ...e,
              stories: e.stories.map((s, j) =>
                j === storyIdx ? { ...s, title } : s
              ),
            }
          : e
      )
    );
  };

  const handleSave = async () => {
    setError("");
    const approvedEpics = epics
      .filter((e) => e.selected)
      .map((e) => ({
        title: e.title,
        description: e.description,
        stories: e.stories
          .filter((s) => s.selected)
          .map(({ selected, ...rest }) => rest),
      }))
      .filter((e) => e.stories.length > 0);

    if (approvedEpics.length === 0) {
      setError("Select at least one epic with one story to save.");
      return;
    }

    setSaving(true);
    try {
      await onSave({ epics: approvedEpics });
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to save approved backlog");
      setSaving(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
      <div className="bg-white rounded-xl max-w-4xl w-full max-h-[90vh] flex flex-col shadow-xl">
        <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Sparkles className="w-5 h-5 text-indigo-600" />
            <h2 className="font-semibold text-slate-900">Review AI-Generated Backlog</h2>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600">
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 overflow-y-auto space-y-6 flex-1">
          <div className="bg-indigo-50 border border-indigo-100 rounded-lg p-4 space-y-2">
            <h3 className="text-sm font-semibold text-indigo-900">Requirement Summary</h3>
            <p className="text-sm text-indigo-800">{proposal.requirement_summary}</p>
          </div>

          {proposal.unclear_points?.length > 0 && (
            <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 space-y-1.5">
              <h3 className="text-sm font-semibold text-amber-900 flex items-center gap-1.5">
                <AlertCircle className="w-4 h-4" /> Unclear Points / Questions
              </h3>
              <ul className="list-disc list-inside text-sm text-amber-800 space-y-1">
                {proposal.unclear_points.map((pt, i) => (
                  <li key={i}>{pt}</li>
                ))}
              </ul>
            </div>
          )}

          {error && (
            <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
              {error}
            </div>
          )}

          <div className="space-y-4">
            {epics.map((epic, eIdx) => (
              <div key={eIdx} className="border border-slate-200 rounded-lg p-4 space-y-3">
                <label className="flex items-center gap-2 font-semibold text-slate-900 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={epic.selected}
                    onChange={() => toggleEpic(eIdx)}
                    className="rounded text-indigo-600"
                  />
                  <span>Epic: {epic.title}</span>
                </label>

                {epic.selected && (
                  <div className="pl-6 space-y-3">
                    {epic.stories.map((story, sIdx) => (
                      <div
                        key={sIdx}
                        className="bg-slate-50 border border-slate-200 rounded-lg p-3 space-y-2"
                      >
                        <div className="flex items-center gap-2">
                          <input
                            type="checkbox"
                            checked={story.selected}
                            onChange={() => toggleStory(eIdx, sIdx)}
                            className="rounded text-indigo-600"
                          />
                          <input
                            type="text"
                            value={story.title}
                            onChange={(e) => updateStoryTitle(eIdx, sIdx, e.target.value)}
                            className="flex-1 text-sm font-medium bg-white border border-slate-300 rounded px-2 py-1"
                          />
                          <span className="text-xs px-2 py-0.5 rounded bg-slate-200 text-slate-700">
                            {story.priority}
                          </span>
                          {story.story_points && (
                            <span className="text-xs px-2 py-0.5 rounded bg-indigo-100 text-indigo-700">
                              {story.story_points} pts
                            </span>
                          )}
                        </div>
                        {story.user_story && (
                          <p className="text-xs text-slate-600 italic">{story.user_story}</p>
                        )}
                        {story.subtasks?.length > 0 && (
                          <div className="text-xs text-slate-500">
                            Subtasks: {story.subtasks.map((st) => st.title).join(" • ")}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="px-6 py-4 border-t border-slate-200 flex justify-end gap-3">
          <button
            onClick={onClose}
            className="px-4 py-2 text-sm text-slate-600 hover:bg-slate-100 rounded-lg"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            disabled={saving}
            className="px-4 py-2 text-sm bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-medium rounded-lg inline-flex items-center gap-1.5"
          >
            <Check className="w-4 h-4" />
            {saving ? "Saving..." : "Approve & Save Selected"}
          </button>
        </div>
      </div>
    </div>
  );
}
