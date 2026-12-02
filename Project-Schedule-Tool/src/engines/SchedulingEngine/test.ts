import { calculateSchedule, remapDependencies } from './index';
import type { Task } from '../../models/Task';



function runTests() {
  console.log('Running Scheduling Engine Tests...\n');

  // Test Case 1: Simple Task, Monday Start
  console.log('Test 1: Simple task 40h, 1 FTE, Monday start');
  const tasks1: Task[] = [
    {
      id: 't1',
      index: 1,
      activity: 'Task 1',
      estimatedHours: 40,
      estimatedDays: 0,
      estimatedWeeks: 0,
      fte: 1,
      dependency: '',
      color: 'yellow',
      status: 'planned'
    }
  ];
  
  const result1 = calculateSchedule(tasks1, '2026-07-20'); // Monday 20 July 2026
  const t1_res = result1.tasks[0];
  console.log(`- Start Date: ${t1_res.calculatedStartDate} (Expected: 2026-07-20)`);
  console.log(`- Finish Date: ${t1_res.calculatedFinishDate} (Expected: 2026-07-24)`);
  console.log(`- Est Days: ${t1_res.estimatedDays} (Expected: 5)`);
  console.log(`- Est Weeks: ${t1_res.estimatedWeeks} (Expected: 1)`);
  console.log(`- Week 1 Assignment: ${t1_res.weekAssignments?.['2026-07-24']} (Expected: 1)\n`);

  if (t1_res.calculatedStartDate !== '2026-07-20' || t1_res.calculatedFinishDate !== '2026-07-24') {
    throw new Error('Test 1 Failed');
  }

  // Test Case 2: Dependency & Weekend Skip
  console.log('Test 2: Dependent task, starts after weekend');
  const tasks2: Task[] = [
    {
      id: 't1',
      index: 1,
      activity: 'Task 1',
      estimatedHours: 40,
      estimatedDays: 0,
      estimatedWeeks: 0,
      fte: 1,
      dependency: '',
      color: 'yellow',
      status: 'planned'
    },
    {
      id: 't2',
      index: 2,
      activity: 'Task 2',
      estimatedHours: 40,
      estimatedDays: 0,
      estimatedWeeks: 0,
      fte: 1,
      dependency: '1',
      color: 'blue',
      status: 'planned'
    }
  ];

  const result2 = calculateSchedule(tasks2, '2026-07-20');
  const t2_res = result2.tasks[1];
  console.log(`- Task 2 Start Date: ${t2_res.calculatedStartDate} (Expected: 2026-07-27)`);
  console.log(`- Task 2 Finish Date: ${t2_res.calculatedFinishDate} (Expected: 2026-07-31)`);
  console.log(`- Task 2 Week 2 Assignment: ${t2_res.weekAssignments?.['2026-07-31']} (Expected: 1)\n`);

  if (t2_res.calculatedStartDate !== '2026-07-27' || t2_res.calculatedFinishDate !== '2026-07-31') {
    throw new Error('Test 2 Failed');
  }

  // Test Case 3: Partial Week (Starting Wednesday)
  console.log('Test 3: Partial week starting Wednesday');
  const tasks3: Task[] = [
    {
      id: 't1',
      index: 1,
      activity: 'Task 1',
      estimatedHours: 40,
      estimatedDays: 0,
      estimatedWeeks: 0,
      fte: 1,
      dependency: '',
      color: 'yellow',
      status: 'planned'
    }
  ];
  // 2026-07-22 is Wednesday. Friday is 2026-07-24.
  // Working days: Wed (1), Thu (2), Fri (3) -> Week 1 (3 days)
  // Mon (4), Tue (5) -> Week 2 (2 days)
  const result3 = calculateSchedule(tasks3, '2026-07-22');
  const t3_res = result3.tasks[0];
  console.log(`- Start Date: ${t3_res.calculatedStartDate} (Expected: 2026-07-22)`);
  console.log(`- Finish Date: ${t3_res.calculatedFinishDate} (Expected: 2026-07-28)`);
  console.log(`- Week 1 Assignment: ${t3_res.weekAssignments?.['2026-07-24']} (Expected: 0.6)`);
  console.log(`- Week 2 Assignment: ${t3_res.weekAssignments?.['2026-07-31']} (Expected: 0.4)\n`);

  if (t3_res.calculatedStartDate !== '2026-07-22' || t3_res.calculatedFinishDate !== '2026-07-28') {
    throw new Error('Test 3 Failed');
  }

  // Test Case 4: Circular Dependency Detection
  console.log('Test 4: Circular dependencies (Task 1 -> Task 2 -> Task 1)');
  const tasks4: Task[] = [
    {
      id: 't1',
      index: 1,
      activity: 'Task 1',
      estimatedHours: 40,
      estimatedDays: 0,
      estimatedWeeks: 0,
      fte: 1,
      dependency: '2',
      color: 'yellow',
      status: 'planned'
    },
    {
      id: 't2',
      index: 2,
      activity: 'Task 2',
      estimatedHours: 40,
      estimatedDays: 0,
      estimatedWeeks: 0,
      fte: 1,
      dependency: '1',
      color: 'blue',
      status: 'planned'
    }
  ];

  const result4 = calculateSchedule(tasks4, '2026-07-20');
  console.log(`- Task 1 Start Date: ${result4.tasks[0].calculatedStartDate} (Expected: 2026-07-20)`);
  console.log(`- Task 2 Start Date: ${result4.tasks[1].calculatedStartDate} (Expected: 2026-07-20)`);
  console.log('- Circular dependency test passed without crash.\n');

  // Test Case 5: Dependent task starts the next working day (mid-week finish)
  console.log('Test 5: Parent finishes Thu 3 Dec 2026 -> child starts Fri 4 Dec 2026');
  const mk = (id: string, index: number, hours: number, dependency = '', extra: Partial<Task> = {}): Task => ({
    id, index, activity: `Task ${index}`, estimatedHours: hours, estimatedDays: 0, estimatedWeeks: 0,
    fte: 1, dependency, color: 'blue', status: 'planned', ...extra
  });
  // Task 1: 4 days starting Mon 30 Nov -> finishes Thu 3 Dec
  const r5 = calculateSchedule([mk('a', 1, 32), mk('b', 2, 16, '1')], '2026-11-30');
  console.log(`- Task 1 Finish: ${r5.tasks[0].calculatedFinishDate} (Expected: 2026-12-03)`);
  console.log(`- Task 2 Start: ${r5.tasks[1].calculatedStartDate} (Expected: 2026-12-04)\n`);
  if (r5.tasks[0].calculatedFinishDate !== '2026-12-03' || r5.tasks[1].calculatedStartDate !== '2026-12-04') {
    throw new Error('Test 5 Failed');
  }

  // Test Case 6: Parent finishes Friday -> child starts Monday
  console.log('Test 6: Parent finishes Friday -> child starts Monday');
  const r6 = calculateSchedule([mk('a', 1, 40), mk('b', 2, 8, '1')], '2026-11-30');
  if (r6.tasks[1].calculatedStartDate !== '2026-12-07') throw new Error('Test 6 Failed');

  // Test Case 7: A pinned manual date does not break a dependency
  console.log('Test 7: Manual start date is ignored when the task has a dependency');
  const r7 = calculateSchedule([mk('a', 1, 32), mk('b', 2, 16, '1', { manualStartDate: '2026-12-21' })], '2026-11-30');
  if (r7.tasks[1].calculatedStartDate !== '2026-12-04') throw new Error('Test 7 Failed');

  // Test Case 8: Inserting a task in the middle shifts everything after it
  console.log('Test 8: Insert a task between 1 and 2; later tasks follow');
  const before = [mk('a', 1, 32), mk('b', 2, 16, '1'), mk('c', 3, 8, '2')];
  const inserted = [before[0], mk('new', 2, 24), before[1], before[2]];
  const after = remapDependencies(before, inserted);
  const deps = after.map(t => t.dependency).join('|');
  console.log(`- Dependencies after insert: ${deps} (Expected: ||1|3)`);
  // old "2" (task b) is now row 3; old "3"... c depended on b, so c -> "3"; b depended on a -> "1"
  if (after[2].dependency !== '1' || after[3].dependency !== '3') throw new Error('Test 8 remap Failed');
  after[1].dependency = '1'; // user chains the new task after Task 1
  after[2].dependency = '2'; // and Task b after the new task
  const r8 = calculateSchedule(after, '2026-11-30');
  console.log(`- New task start: ${r8.tasks[1].calculatedStartDate} (Expected: 2026-12-04)`);
  console.log(`- Old Task 2 start: ${r8.tasks[2].calculatedStartDate} (Expected: 2026-12-09)`);
  console.log(`- Old Task 3 start: ${r8.tasks[3].calculatedStartDate} (Expected: 2026-12-11)\n`);
  if (
    r8.tasks[1].calculatedStartDate !== '2026-12-04' ||
    r8.tasks[2].calculatedStartDate !== '2026-12-09' ||
    r8.tasks[3].calculatedStartDate !== '2026-12-11'
  ) {
    throw new Error('Test 8 Failed');
  }

  console.log('ALL TESTS PASSED SUCCESSFULLY!');
}

runTests();
