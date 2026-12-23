-- One row per simulated hour, including hours with no transactions, so that
-- gaps show up as gaps in a chart instead of being skipped.

with bounds as (

    select max(step_number) as last_step from {{ ref('stg_transactions') }}

),

hours as (

    select unnest(generate_series(1, last_step))::integer as step_number from bounds

)

select
    step_number,
    (step_number - 1) // 24 + 1                     as day_number,
    (step_number - 1) % 24                          as hour_of_day,
    timestamp '{{ var("simulation_start") }}' + to_hours(step_number - 1) as assumed_timestamp,
    assumed_timestamp::date                         as assumed_date
from hours
