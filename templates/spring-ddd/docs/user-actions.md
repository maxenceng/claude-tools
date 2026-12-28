# User actions

What a user can do with the application, and the command that tries it on the build in this
checkout. A change is tried here before it is reviewed: run the rows it touches, and one unhappy case.
A change that adds something a user can do adds its row.

Start the application with `make run` in another shell, and stop it afterwards. A row that starts a program
this project does not own, sends something, costs money or touches real data says **ask first**.

| A user can | Try it | What shows it works |
|---|---|---|
| See how popular a course is | `curl -s 'localhost:8080/api/courses/popularity?title=Refactoring'` | `200` with the title and its popularity. Until a real catalogue is configured, `503` and "The training catalogue did not answer" |
| Learn that a title is missing | `curl -s 'localhost:8080/api/courses/popularity?title='` | `400`, and a `detail` naming the title |
| Do the same on screen | `make -C frontend dev`, then look a title up | the popularity, or the server's message with Retry; a blank title sends nothing |
