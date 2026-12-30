import TaskCard from "./TaskCard";

const COLUMNS = [
  { key: "TODO", label: "To Do", color: "border-t-slate-400" },
  { key: "IN_PROGRESS", label: "In Progress", color: "border-t-indigo-500" },
  { key: "DONE", label: "Done", color: "border-t-emerald-500" },
];

export default function KanbanBoard({ epics, members, onStatusChange, onAssigneeChange, onDelete }) {
  const items = [];
  for (const epic of epics) {
    for (const story of epic.stories || []) {
      items.push({ ...story, type: "story", epicTitle: epic.title });
      for (const sub of story.subtasks || []) {
        items.push({ ...sub, type: "subtask", storyTitle: story.title });
      }
    }
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {COLUMNS.map((col) => {
        const colItems = items.filter((i) => i.status === col.key);
        return (
          <div
            key={col.key}
            className={`bg-slate-100 rounded-xl p-3 border-t-4 ${col.color} min-h-[360px]`}
          >
            <div className="flex items-center justify-between mb-3 px-1">
              <h3 className="font-semibold text-sm text-slate-800">{col.label}</h3>
              <span className="text-xs font-medium bg-white text-slate-600 px-2 py-0.5 rounded-full border border-slate-200">
                {colItems.length}
              </span>
            </div>
            <div className="space-y-3">
              {colItems.length === 0 ? (
                <p className="text-xs text-slate-400 text-center py-8">No items</p>
              ) : (
                colItems.map((item) => (
                  <TaskCard
                    key={`${item.type}-${item.id}`}
                    item={item}
                    type={item.type}
                    members={members}
                    onStatusChange={onStatusChange}
                    onAssigneeChange={onAssigneeChange}
                    onDelete={onDelete}
                  />
                ))
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
