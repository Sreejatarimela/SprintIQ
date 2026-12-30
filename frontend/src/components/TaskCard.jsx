const PRIORITY_STYLES = {
  HIGH: "bg-red-100 text-red-700",
  MEDIUM: "bg-amber-100 text-amber-700",
  LOW: "bg-slate-100 text-slate-700",
};

export default function TaskCard({ item, type, members, onStatusChange, onAssigneeChange, onDelete }) {
  const assignee = members.find((m) => m.user_id === item.assignee_id);

  return (
    <div className="bg-white rounded-lg border border-slate-200 p-3 shadow-sm space-y-2">
      <div className="flex items-start justify-between gap-2">
        <div>
          <span className="text-[10px] uppercase tracking-wider font-semibold text-indigo-600">
            {type}
          </span>
          <h4 className="font-medium text-sm text-slate-900 leading-snug">{item.title}</h4>
        </div>
        <span
          className={`text-[11px] font-medium px-2 py-0.5 rounded-full shrink-0 ${
            PRIORITY_STYLES[item.priority] || PRIORITY_STYLES.MEDIUM
          }`}
        >
          {item.priority}
        </span>
      </div>

      {item.epicTitle && (
        <p className="text-xs text-slate-500 truncate">Epic: {item.epicTitle}</p>
      )}
      {item.storyTitle && (
        <p className="text-xs text-slate-500 truncate">Story: {item.storyTitle}</p>
      )}

      <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
        <select
          value={item.status}
          onChange={(e) => onStatusChange(type, item.id, e.target.value)}
          className="text-xs border border-slate-200 rounded px-1.5 py-1 bg-slate-50 text-slate-700"
        >
          <option value="TODO">To Do</option>
          <option value="IN_PROGRESS">In Progress</option>
          <option value="DONE">Done</option>
        </select>

        <select
          value={item.assignee_id || ""}
          onChange={(e) => onAssigneeChange(type, item.id, e.target.value || null)}
          className="text-xs border border-slate-200 rounded px-1.5 py-1 bg-slate-50 text-slate-700 max-w-[130px]"
        >
          <option value="">Unassigned</option>
          {members.map((m) => (
            <option key={m.user_id} value={m.user_id}>
              {m.user.name}
            </option>
          ))}
        </select>

        <button
          onClick={() => onDelete(type, item.id)}
          className="text-xs text-slate-400 hover:text-red-600 ml-auto"
          title="Delete"
        >
          Delete
        </button>
      </div>

      {assignee && (
        <div className="text-[11px] text-slate-500">Assigned to: {assignee.user.name}</div>
      )}
    </div>
  );
}
