# Mini AI Scrum Assistant

## Complete Project Context

### 1. Project summary

We are planning to build a **Mini AI Scrum Assistant**, an AI-powered
Agile project-management web application for small software-development
teams.

The application will combine ordinary project-management features with
an AI assistant that can understand project requirements, create a
structured development backlog, search existing project tasks, identify
possible duplicates, and help users manage sprint work.

The central idea is to help a team move from a rough project description
to a clear, organized, reviewable set of development tasks.

This is a second-year B.Tech Artificial Intelligence and Data Science
project being developed with Software Development Engineering (SDE)
internship preparation in mind. The project should demonstrate real
software-engineering ability---not just an AI chatbot or a basic CRUD
application.

### 2. The problem

When a team starts a software project, it must turn requirements into
manageable pieces of work. This often involves:

-   Understanding project descriptions or product requirements.
-   Identifying features and functional requirements.
-   Breaking features into Epics, User Stories, and Subtasks.
-   Writing acceptance criteria.
-   Estimating effort and assigning priority.
-   Checking whether similar tasks already exist.
-   Organizing work into sprints.
-   Assigning tasks and tracking progress.

Doing these activities manually takes time and can lead to unclear
stories, missing requirements, duplicated work, and poorly organized
backlogs.

Our application aims to assist with these activities while keeping the
team in control of decisions.

### 3. The proposed product

A user creates a project in the web application and enters a description
of what they want to build. The AI analyzes the description and proposes
a structured Agile backlog.

The intended hierarchy is:

``` text
Project
└── Epic
    └── User Story
        └── Subtask
```

Each generated user story should include:

-   A clear title.
-   A description.
-   A user-story statement, such as "As a customer, I want to ... so
    that ...".
-   Acceptance criteria.
-   Suggested priority.
-   Suggested effort or story points.

The user can inspect, edit, approve, or reject the generated items. Only
approved items are saved to the project's backlog.

The application also provides a Scrum board for managing the work after
it has been created.

### 4. Example user journey

Imagine a user wants to build an online food-delivery application.

They enter:

> I want to develop an online food-delivery application where customers
> can register, browse restaurants, order food, make payments, and track
> deliveries.

The system may identify features such as:

-   Customer authentication.
-   Restaurant browsing.
-   Food ordering.
-   Payment management.
-   Delivery tracking.

It can then propose Epics and related Stories.

**Epic: User Authentication**

Possible Stories: - Customer registration. - Customer login. - Password
recovery.

Possible subtasks for customer registration: - Design the registration
interface. - Create the registration API. - Validate user input. - Hash
passwords securely. - Connect the frontend to the backend.

The AI should also propose acceptance criteria and reasonable
priorities. These are suggestions for the user to review, not
unquestionable decisions.

### 5. Main application capabilities

#### A. User and project management

Users should be able to:

-   Register and log in.
-   Create, view, edit, and delete projects.
-   Add team members to projects.
-   View project details.
-   Manage project membership and permissions.

#### B. Requirement analysis

Users can enter a project description in natural language. The AI
should:

-   Identify the main features.
-   Extract functional requirements.
-   Identify relevant non-functional requirements where possible.
-   Group requirements into logical modules.
-   Produce a readable project summary.
-   Highlight ambiguity or missing information rather than inventing
    requirements.

PDF-based PRD upload may be considered as a later enhancement; it is not
essential to the first version.

#### C. AI backlog generation

The system should generate:

-   Epics.
-   User Stories.
-   Subtasks.
-   Acceptance criteria.
-   Suggested priorities.
-   Suggested effort estimates.

The generated response must follow a defined data structure and be
validated before it is shown to the user. Users must be able to edit the
proposed backlog before saving it.

#### D. Scrum board and sprint management

The application should include a Kanban-style board with statuses such
as:

-   To Do.
-   In Progress.
-   Done.

Users should be able to:

-   Create and manage sprints.
-   Assign tasks to team members.
-   Change task status.
-   Set priorities and due dates.
-   Search and filter tasks.
-   View sprint progress and pending work.

#### E. AI Scrum Assistant

The application should include a chat interface through which users can
ask questions and request actions related to their project.

Example requests:

-   "Generate development tasks for this project."
-   "Show all pending high-priority tasks."
-   "Do we already have a login feature?"
-   "Generate user stories for payment integration."
-   "Show tasks assigned to me."
-   "Change this task's status to In Progress."

The assistant must use actual project data for searches and updates. It
must not invent database results or claim that an operation succeeded
unless the backend confirms it.

### 6. The AI agent

The main differentiating feature is a **single AI agent with multiple
tools**.

We do not intend to start with a complicated multi-agent architecture.
One agent should understand the user's request and choose an appropriate
tool.

The initial planned tools are:

**Requirement Analysis Tool** - Analyze a project description. - Extract
requirements and features. - Organize requirements into modules.

**Backlog Search Tool** - Search tasks in the current project. -
Retrieve matching task details. - Search by title, description, status,
priority, or other relevant fields. - Return existing records so the
agent can answer using real data.

**Task Generation Tool** - Generate Epics, Stories, and Subtasks. -
Generate acceptance criteria. - Suggest priority and effort estimates. -
Return structured output for validation and review.

**Task Management Tool** - Retrieve task details. - Update task fields
or status when requested and authorized. - Use backend validation and
permission checks before making changes.

The agent should select tools based on the user's request. Some requests
may require more than one tool. For example, generating a backlog may
involve analyzing requirements, searching existing tasks, and then
generating only the missing or non-overlapping tasks.

The agent is not allowed to bypass application authorization or directly
make unrestricted database changes. Tools should call controlled backend
services.

### 7. Duplicate and similar-task detection

A key feature is warning users when a proposed task may overlap with an
existing task.

Example:

-   Existing task: "Implement user authentication."
-   Proposed task: "Develop login functionality."

These may describe overlapping work even though the wording differs.

For the initial version, duplicate detection can use text normalization
and a straightforward similarity approach. It should compare relevant
task titles and descriptions within the same project.

The system should show possible matches and let the user decide what to
do. It should not automatically delete or reject a task, because similar
wording does not always mean the tasks are duplicates.

A later enhancement could use embeddings and semantic similarity search,
potentially with ChromaDB.

### 8. Human review and control

AI-generated content should be treated as a proposal.

For backlog generation:

1.  The AI creates proposed backlog items.
2.  The application validates the structure.
3.  The user reviews the proposed Epics, Stories, and Subtasks.
4.  The user edits, approves, or rejects items.
5.  The backend saves approved items.
6.  The Scrum board displays the saved tasks.

For operations that modify existing project data, the application must
enforce user permissions and provide suitable confirmation. The system
should clearly distinguish a proposed action from a completed action.

### 9. Initial technology direction

The planned technology stack is:

**Frontend** - React. - Tailwind CSS. - Axios. - React Router.

**Backend** - Node.js. - Express.js. - REST APIs.

**Database** - PostgreSQL is the preferred initial choice, because the
project has relational data such as users, projects, project
memberships, sprints, Epics, Stories, Subtasks, and assignments.

**AI** - Google Gemini API. - LangChain.js for agent and tool
integration. - Zod for validating structured AI output.

**Testing and development** - Jest or Vitest. - Supertest. - Postman. -
Git and GitHub. - VS Code.

The exact libraries and versions should be selected during
implementation and checked for current compatibility.

### 10. Possible future enhancements

These are not requirements for the first working version:

-   LangGraph for more advanced agent orchestration and workflow state.
-   ChromaDB and embeddings for semantic retrieval.
-   Retrieval-Augmented Generation (RAG) over project documents.
-   PDF PRD upload and parsing.
-   Jira integration.
-   More advanced sprint-planning recommendations.
-   Reporting and analytics.

The first version should remain achievable and understandable. These
enhancements should be added only when the core product works reliably.

### 11. Engineering qualities we want

Although AI is a major feature, this is also an SDE-focused project. The
application should demonstrate:

-   Clear REST API design.
-   A well-designed relational database schema.
-   Correct use of primary keys, foreign keys, constraints, and indexes.
-   Authentication and authorization.
-   Input validation and safe error handling.
-   Modular backend code.
-   Efficient search, filtering, and pagination.
-   Database transactions where appropriate.
-   Safe handling of concurrent updates.
-   Unit and integration tests.
-   Secure API-key and environment-variable management.
-   Clear Git history and useful project documentation.

The frontend, backend, database access, AI service, and agent tools
should have clear responsibilities rather than being placed in a few
large files.

### 12. High-level system flow

``` text
User
 |
 v
React Frontend
 |
 | REST API requests
 v
Node.js + Express Backend
 |
 |-------------------------------|
 |                               |
 v                               v
PostgreSQL                   AI Service
                                 |
                                 v
                             Gemini API
                                 |
                                 v
                         Single Scrum Agent
                                 |
                    -------------------------
                    |           |           |
                    v           v           v
                Requirement  Backlog     Task
                 Analysis     Search   Generation
                    Tool       Tool       Tool
                    |
                    v
             Validated proposal
                    |
                    v
             Human review/approval
                    |
                    v
             Backend saves approved data
                    |
                    v
             Scrum Board / Sprint View
```

The backend remains responsible for authentication, authorization,
business rules, validation, and database writes. The agent accesses
project information through controlled tools exposed by the backend.

### 13. Expected final outcome

The finished application should allow a team to:

1.  Register and create a software project.
2.  Add and manage project members.
3.  Enter project requirements in natural language.
4.  Receive an AI-generated requirement summary.
5.  Generate a hierarchy of Epics, User Stories, and Subtasks.
6.  Review and approve generated backlog items.
7.  Search existing tasks through the AI assistant.
8.  Identify potential duplicate tasks.
9.  Create sprints and assign work.
10. Track tasks through a Scrum board.
11. Ask the AI assistant questions about actual project data.
12. Request authorized task updates through the assistant.

The final product should be functional, maintainable, testable, and
suitable for a GitHub portfolio and SDE internship interviews.

### 14. Project positioning

This project is intended to demonstrate the ability to build a real
software product by combining backend engineering, database design,
frontend development, and practical AI integration.

The AI agent is the differentiating feature, but the quality of the
APIs, database design, business logic, validation, testing, and overall
reliability is equally important.

The initial goal is a reliable single-agent Scrum assistant with useful
tools---not a large multi-agent system built for complexity's sake.
