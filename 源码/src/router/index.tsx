import { createBrowserRouter, Navigate } from 'react-router-dom';
import AppLayout from '../components/layout/AppLayout';
import TaskCreate from '../views/TaskCreate';
import TaskList from '../views/TaskList';
import TaskRun from '../views/TaskRun';
import TaskReport from '../views/TaskReport';
import AgentTargetConfig from '../views/AgentTargetConfig';

const router = createBrowserRouter([
  {
    path: '/',
    element: <AppLayout />,
    children: [
      { index: true, element: <Navigate to="/tasks" replace /> },
      { path: 'tasks', element: <TaskList /> },
      { path: 'tasks/new', element: <TaskCreate /> },
      { path: 'tasks/:id/run', element: <TaskRun /> },
      { path: 'tasks/:id/report', element: <TaskReport /> },
      { path: 'agent-configs', element: <AgentTargetConfig /> },
    ],
  },
]);

export default router;
