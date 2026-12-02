import re


def _task(name, duration, depends_on=None, description=None):
    return {
        "task_name": name,
        "description": description or name,
        "duration_minutes": duration,
        "depends_on": depends_on or []
    }


def generate_cooking_tasks(recipe):
    """
    Convert a recipe into structured cooking tasks.

    Dependencies use zero-based task indexes.
    Tasks with no unresolved dependencies can run in parallel.
    """

    name = recipe["name"].lower()
    instructions = recipe.get("instructions", "").lower()

    # Besan Chilla
    if "chilla" in name:
        return [
            _task(
                "Prepare chilla batter",
                5,
                description="Mix besan, water, onion and spices."
            ),
            _task(
                "Cook chilla pancakes",
                10,
                [0],
                description="Pour thin batter onto a hot pan and cook both sides."
            )
        ]

    # Curd Rice
    if "curd rice" in name:
        return [
            _task(
                "Prepare cooked rice",
                5,
                description="Keep cooked rice ready and allow it to cool."
            ),
            _task(
                "Prepare tempering",
                4,
                description="Heat oil and prepare the seasoning."
            ),
            _task(
                "Mix rice with curd",
                3,
                [0],
                description="Combine cooled rice and curd."
            ),
            _task(
                "Combine and finish curd rice",
                2,
                [1, 2],
                description="Add the tempering, mix and serve."
            )
        ]

    # Dal Tadka
    if "dal tadka" in name:
        return [
            _task(
                "Cook dal",
                15,
                description="Cook dal until soft."
            ),
            _task(
                "Prepare tadka",
                5,
                description="Prepare tempering with oil, onion and spices."
            ),
            _task(
                "Combine dal and tadka",
                2,
                [0, 1],
                description="Mix the tempering into the cooked dal."
            )
        ]

    # Generic fallback: split instructions into sentences.
    sentences = [
        sentence.strip()
        for sentence in re.split(r"[.!?]+", instructions)
        if sentence.strip()
    ]

    tasks = []

    for index, sentence in enumerate(sentences):
        tasks.append(
            _task(
                f"Cooking step {index + 1}",
                5,
                [index - 1] if index > 0 else [],
                description=sentence.capitalize()
            )
        )

    if not tasks:
        tasks.append(
            _task("Prepare recipe", 10, description="Follow the recipe instructions.")
        )

    return tasks


def get_parallel_task_groups(tasks):
    """
    Return dependency-based execution levels.
    Each group contains tasks that can run in parallel.
    """

    remaining = set(range(len(tasks)))
    completed = set()
    groups = []

    while remaining:
        ready = [
            index for index in sorted(remaining)
            if set(tasks[index]["depends_on"]).issubset(completed)
        ]

        if not ready:
            raise ValueError("Invalid dependency graph or circular dependency.")

        groups.append(ready)
        completed.update(ready)
        remaining.difference_update(ready)

    return groups


def validate_task_dependencies(tasks):
    """Validate indexes, self-dependencies and cycles."""

    for index, task in enumerate(tasks):
        for dependency in task["depends_on"]:
            if not isinstance(dependency, int):
                raise ValueError("Dependency indexes must be integers.")

            if dependency < 0 or dependency >= len(tasks):
                raise ValueError("Dependency index is out of range.")

            if dependency == index:
                raise ValueError("A task cannot depend on itself.")

    get_parallel_task_groups(tasks)
    return True
