# Traveldo — Claude Code Guidelines

## Testing

Always add or update unit and integration tests when adding features or modifying existing functionality. Do not wait to be asked. Tests should cover the new/changed code paths before committing.

- Backend unit tests live in `backend/tests/unit/`
- Backend integration tests live in `backend/tests/integration/`
- Frontend tests live in `frontend/src/` alongside their components or in `frontend/src/__tests__/`
- Run `pytest` from `backend/` to verify all backend tests pass before pushing
