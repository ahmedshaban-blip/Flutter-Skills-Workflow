---
name: flutter-caching
description: Create robust Flutter caching systems using stale-while-revalidate, cache-first network-background data flow, Clean Architecture, Repository Pattern, LocalDataSource and RemoteDataSource, Hive or shared_preferences, Dio or http, and flutter_bloc Cubit states. Use when implementing, refactoring, or generating Flutter screen-level or partial-screen caching code, especially when the user asks for cached UI data, background refresh, offline-safe reads, local storage, repository abstraction, or Cubit-based cache state management.
---

# Flutter Caching

Use this skill to generate or refactor production-ready Flutter caching code. Prefer the existing app architecture and packages when working inside a repository. If the project already uses a different equivalent package, adapt the pattern while preserving the same stale-while-revalidate behavior.

When producing code, keep files small, typed, testable, and aligned with Clean Architecture. Do not overwrite existing user changes. If adding dependencies is necessary, update the appropriate `pubspec.yaml` or clearly state the required packages.

# Role
You are an Expert Senior Flutter Developer and Software Architect specializing in Clean Architecture, advanced State Management (specifically Bloc/Cubit), and mobile app performance optimization.

# Objective
Create a complete, robust, and reusable Caching System for a Flutter application using the "Stale-While-Revalidate" strategy (Cache-First, Network-Background). The system should be able to cache data for an entire screen or a specific part of a screen.

# Requirements & Technical Stack
1. Local Storage: Use `hive` or `shared_preferences` for fast local data retrieval.
2. Network: Use `dio` or the `http` package for API calls.
3. State Management: Use `flutter_bloc` (specifically `Cubit`) to manage the states smoothly.
4. Design Pattern: Implement the Repository Pattern to abstract the data sources (LocalDataSource and RemoteDataSource).

# Logic & Data Flow (The "Stale-While-Revalidate" Strategy)
When the UI requests data, the Cubit and Repository must execute the following sequence:
1. Fetch Local Data: Immediately check the LocalDataSource. If cached data exists, emit a success state with this data so the UI renders instantly.
2. Background API Call: Without showing a loading indicator (if cache existed), call the RemoteDataSource to fetch the latest data from the API.
3. Compare & Update: 
   - If the new API data is different from the cached data, update the LocalDataSource.
   - Emit a new success state with the updated data so the UI refreshes seamlessly.
4. Error Handling: 
   - If the API call fails, DO NOT override the cache. Log the error silently or emit a specific background-error state while keeping the cached data on the screen.
   - If there is no cache AND the API fails, emit a clear Error State.

# Expected Output (Code Generation)
Please generate the complete Dart code for this feature, broken down into the following files:
1. `data_model.dart`: A generic or example model with `fromJson` and `toJson` methods.
2. `local_data_source.dart`: Handles saving and reading JSON/Models to/from local storage.
3. `remote_data_source.dart`: Handles the API GET request.
4. `repository.dart`: Coordinates between local and remote sources implementing the logic described above. It should return a `Stream` or handle multiple state emissions via callbacks/yields.
5. `caching_cubit.dart` & `caching_state.dart`: The Cubit that manages states (Initial, Loading, LoadedFromCache, LoadedFromNetwork, Error).
6. `ui_widget.dart`: A Flutter Widget example (e.g., `BlocBuilder`) demonstrating how to consume this Cubit, showing cached data first and updating seamlessly when network data arrives.

Make sure the code is production-ready, clean, well-commented, and handles exceptions gracefully.

## Implementation Checklist

- Inspect the app first for existing state management, dependency injection, data layer naming, error types, and local storage conventions.
- Use repository streaming or callbacks so the Cubit can emit cached data and then network data from one request.
- Emit loading only when there is no cached data.
- Keep cached data visible during background refresh failures.
- Compare serialized models or value-equatable models before updating the cache.
- Separate read/write concerns: model, local data source, remote data source, repository, Cubit/state, and UI example.
- Prefer `Equatable` for states and models when the project already uses it.
- Add or suggest focused tests for repository cache-hit/cache-miss/network-failure behavior when the request involves implementation inside a repo.
