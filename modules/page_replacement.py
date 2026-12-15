
# ==================================================
# INPUT VALIDATION
# ==================================================

def validate_inputs(reference_string, frame_count):

    # Check that frame count is a positive integer
    if isinstance(frame_count, bool) or not isinstance(frame_count, int):
        raise ValueError("Frame count must be a whole number.")

    if frame_count <= 0:
        raise ValueError("Frame count must be greater than zero.")

    # Check that reference string is a list or tuple
    if not isinstance(reference_string, (list, tuple)):
        raise ValueError("Reference string must be a list or tuple.")

    # Check every page number
    for page in reference_string:

        if isinstance(page, bool) or not isinstance(page, int):
            raise ValueError("Page numbers must be whole numbers.")

        if page < 0:
            raise ValueError("Page numbers cannot be negative.")

# VALLEY VIEW UNIVERSITY
# OPERATING SYSTEMS - FALL 2026
# MODULE 2: PAGE REPLACEMENT ALGORITHMS
# Module Owner: Kwabena
#
# ALGORITHM 1: FIFO (First In, First Out)


def fifo(reference_string, frame_count):

    validate_inputs(reference_string, frame_count)

    # Create empty memory frames
    frames = [None] * frame_count

    # Store pages according to arrival order
    page_queue = []

    # Store simulation steps
    trace = []

    # Counters
    total_hits = 0
    total_faults = 0

    # Process each requested page
    for page in reference_string:

        replaced_page = None

        # Check whether page is already in memory
        if page in frames:

            status = "HIT"
            total_hits += 1

        else:

            status = "FAULT"
            total_faults += 1

            # If an empty frame exists
            if None in frames:

                empty_index = frames.index(None)
                frames[empty_index] = page

            else:

                # Remove the oldest page
                oldest_page = page_queue.pop(0)

                frame_index = frames.index(oldest_page)

                replaced_page = oldest_page
                frames[frame_index] = page

            # Add the new page to the queue
            page_queue.append(page)

        # Record the current state
        trace.append({
            "page": page,
            "frames": frames.copy(),
            "status": status,
            "replaced_page": replaced_page
        })

    # Calculate page fault rate
    if len(reference_string) > 0:
        fault_rate = total_faults / len(reference_string)
    else:
        fault_rate = 0

    return {
        "trace": trace,
        "total_hits": total_hits,
        "total_faults": total_faults,
        "fault_rate": fault_rate
    }

# ==================================================
# ALGORITHM 2: LRU (LEAST RECENTLY USED)
# Module Owner: Kwabena
# ==================================================

def lru(reference_string, frame_count):

    validate_inputs(reference_string, frame_count)

    # Create empty memory frames
    frames = [None] * frame_count

    # Track the last time each page was used
    last_used = {}

    # Store simulation steps
    trace = []

    # Count hits and faults
    total_hits = 0
    total_faults = 0

    # Process each requested page
    for time, page in enumerate(reference_string):

        replaced_page = None

        # Check whether page is already in memory
        if page in frames:

            status = "HIT"
            total_hits += 1

        else:

            status = "FAULT"
            total_faults += 1

            # Check for an empty frame
            if None in frames:

                empty_index = frames.index(None)
                frames[empty_index] = page

            else:

                # Find the page used least recently
                least_recent_page = min(
                    frames,
                    key=lambda p: last_used[p]
                )

                # Find its frame
                frame_index = frames.index(least_recent_page)

                # Replace the least recently used page
                replaced_page = least_recent_page
                frames[frame_index] = page

        # Update the last-used time
        last_used[page] = time

        # Save this simulation step
        trace.append({
            "page": page,
            "frames": frames.copy(),
            "status": status,
            "replaced_page": replaced_page
        })

    # Calculate fault rate
    if len(reference_string) > 0:
        fault_rate = total_faults / len(reference_string)
    else:
        fault_rate = 0

    # Return simulation results
    return {
        "trace": trace,
        "total_hits": total_hits,
        "total_faults": total_faults,
        "fault_rate": fault_rate
    }

# ==================================================
# ALGORITHM 3: OPTIMAL PAGE REPLACEMENT
# Module Owner: Kwabena
# ==================================================

def optimal(reference_string, frame_count):

    validate_inputs(reference_string, frame_count)
    # Create empty memory frames
    frames = [None] * frame_count

    # Store simulation steps
    trace = []

    # Count hits and faults
    total_hits = 0
    total_faults = 0

    # Process each requested page
    for index, page in enumerate(reference_string):

        replaced_page = None

        # Check whether page is already in memory
        if page in frames:

            status = "HIT"
            total_hits += 1

        else:

            status = "FAULT"
            total_faults += 1

            # Check for an empty frame
            if None in frames:

                empty_index = frames.index(None)
                frames[empty_index] = page

            else:

                # Get all future page requests
                future_pages = reference_string[index + 1:]

                # Find the page needed farthest in the future
                def next_use(resident_page):

                    if resident_page in future_pages:
                        return future_pages.index(resident_page)

                    # Never used again: highest priority for removal
                    return float("inf")

                # Select the page to replace
                page_to_remove = max(
                    frames,
                    key=next_use
                )

                # Find its frame
                frame_index = frames.index(page_to_remove)

                # Replace the selected page
                replaced_page = page_to_remove
                frames[frame_index] = page

        # Record the current memory state
        trace.append({
            "page": page,
            "frames": frames.copy(),
            "status": status,
            "replaced_page": replaced_page
        })

    # Calculate fault rate
    if len(reference_string) > 0:
        fault_rate = total_faults / len(reference_string)
    else:
        fault_rate = 0

    # Return simulation results
    return {
        "trace": trace,
        "total_hits": total_hits,
        "total_faults": total_faults,
        "fault_rate": fault_rate
    }

# ==================================================
# ALGORITHM 4: CLOCK PAGE REPLACEMENT
# Module Owner: Kwabena
# ==================================================

def clock(reference_string, frame_count):

    validate_inputs(reference_string, frame_count)

    # Create empty memory frames
    frames = [None] * frame_count

    # Create reference bits for each frame
    reference_bits = [0] * frame_count

    # Circular pointer starts at frame 0
    pointer = 0

    # Store simulation steps
    trace = []

    # Count hits and faults
    total_hits = 0
    total_faults = 0

    # Process each requested page
    for page in reference_string:

        replaced_page = None

        # Check whether page is already in memory
        if page in frames:

            status = "HIT"
            total_hits += 1

            # Give the page a second chance
            frame_index = frames.index(page)
            reference_bits[frame_index] = 1

        else:

            status = "FAULT"
            total_faults += 1

            # Search for a frame with reference bit 0
            while (
                frames[pointer] is not None
                and reference_bits[pointer] == 1
            ):

                # Give this page a second chance
                reference_bits[pointer] = 0

                # Move pointer to next frame
                pointer = (pointer + 1) % frame_count

            # Remember the page being replaced
            replaced_page = frames[pointer]

            # Load the new page
            frames[pointer] = page

            # Set its reference bit to 1
            reference_bits[pointer] = 1

            # Move pointer forward
            pointer = (pointer + 1) % frame_count

        # Record the current memory state
        trace.append({
            "page": page,
            "frames": frames.copy(),
            "reference_bits": reference_bits.copy(),
            "pointer": pointer,
            "status": status,
            "replaced_page": replaced_page
        })

    # Calculate fault rate
    if len(reference_string) > 0:
        fault_rate = total_faults / len(reference_string)
    else:
        fault_rate = 0

    # Return simulation results
    return {
        "trace": trace,
        "total_hits": total_hits,
        "total_faults": total_faults,
        "fault_rate": fault_rate
    }

def simulate_page_replacement(reference_string, frame_count, algorithm):
    """
    Shared interface for running page replacement algorithms.
    """

    algorithm = algorithm.upper()

    algorithms = {
        "FIFO": fifo,
        "LRU": lru,
        "OPTIMAL": optimal,
        "CLOCK": clock
    }

    if algorithm not in algorithms:
        raise ValueError(
            "Invalid algorithm. Choose FIFO, LRU, OPTIMAL, or CLOCK."
        )

    return algorithms[algorithm](reference_string, frame_count)
