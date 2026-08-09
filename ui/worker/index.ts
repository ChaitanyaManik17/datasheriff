import handler from 'vinext/server/app-router-entry';

type WorkerEnv = Parameters<typeof handler.fetch>[1];
type WorkerContext = Parameters<typeof handler.fetch>[2];

const worker = {
  fetch(request: Request, env: WorkerEnv, context: WorkerContext) {
    return handler.fetch(request, env, context);
  },
};

export default worker;
