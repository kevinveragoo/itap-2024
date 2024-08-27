## Frequently Used Command Line

```
// Merge external branch to main, accepting the external's commits when conflict arises.
git merge -X theirs main

// Merge external branch to main, accepting the main's commits when conflict arises.
git merge -X ours main

// Reset the physical sqlite file
npx prisma migrate dev --name init

// For when working on the wrong branch
git stash
git checkout {intended branch name}
git stash apply

// For undo UNCOMPLETE MERGE
git reset --merge

// For commit regrets
git reset --hard <COMMIT SHA>
git push -f
```