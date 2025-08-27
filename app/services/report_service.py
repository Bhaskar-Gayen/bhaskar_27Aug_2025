import pandas as pd
import asyncio
import pytz
import datetime as dt
from typing import Dict, List, Tuple
import logging
from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import select

from app.models.menu_hours import MenuHours
from app.models.store_status import StoreStatus
from app.models.store_time_zone import StoreTimezone

logger = logging.getLogger(__name__)

class StoreReportService:
    def __init__(self, db_session_factory, max_workers: int = 10):
        self.db_session_factory = db_session_factory
        self.current_timestamp = None
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        self._semaphore = asyncio.Semaphore(max_workers)
        logger.info("StoreReportService initialized")

    async def generate_report(self) -> List[Dict]:
        logger.info("Starting report generation")
        async with self.db_session_factory() as session:  
            logger.info("Fetching store status from database")
            status_result = await session.execute(
                select(StoreStatus.store_id,
                       StoreStatus.timestamp_utc,
                       StoreStatus.status)
                .order_by(StoreStatus.store_id, StoreStatus.timestamp_utc)
            )
            logger.info("Fetching business hours from database")
            business_hours_result = await session.execute(
                select(MenuHours.store_id,
                       MenuHours.day_of_week,
                       MenuHours.start_time_local,
                       MenuHours.end_time_local)
            )
            logger.info("Fetching timezones from database")
            timezone_result = await session.execute(
                select(StoreTimezone.store_id, StoreTimezone.timezone_str)
            )

            status_df = pd.DataFrame([row._asdict() for row in status_result.fetchall()])
            business_df = pd.DataFrame([row._asdict() for row in business_hours_result.fetchall()])
            timezone_df = pd.DataFrame([row._asdict() for row in timezone_result.fetchall()])

            logger.info(f"Loaded {len(status_df)} status rows, {len(business_df)} business hours, "
                        f"{len(timezone_df)} timezones")
            return await self._process_data_async(status_df, business_df, timezone_df)

    async def _process_data_async(self, status_df, business_df, timezone_df):
        status_df['timestamp_utc'] = pd.to_datetime(status_df['timestamp_utc'], errors='coerce', utc=True)
        status_df = status_df.dropna(subset=['timestamp_utc'])
        self.current_timestamp = status_df['timestamp_utc'].max()
        logger.info(f"Current timestamp for report: {self.current_timestamp}")

        tasks = [
            self._calculate_store_metrics_async(store_id, status_df, business_df, timezone_df)
            for store_id in status_df['store_id'].unique()
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        final_results = []
        for store_id, res in zip(status_df['store_id'].unique(), results):
            if isinstance(res, Exception):
                logger.error(f"Error calculating metrics for store {store_id}: {res}")
                final_results.append(self._empty_metrics(store_id))
            else:
                final_results.append(res)
                logger.info(f"Metrics calculated successfully for store {store_id}")

        logger.info("Completed processing all stores")
        return final_results

    async def _process_complex_data_async(self, df):
        df['timestamp_utc'] = pd.to_datetime(df['timestamp_utc'], utc=True)
        self.current_timestamp = df['timestamp_utc'].max()
        status_df = df[['store_id', 'timestamp_utc', 'status']].drop_duplicates()
        business_df = df[['store_id', 'day_of_week', 'start_time_local', 'end_time_local']].dropna().drop_duplicates()
        timezone_df = df[['store_id', 'timezone_str']].dropna().drop_duplicates()

        return await self._process_data_async(status_df, business_df, timezone_df)


    def _empty_metrics(self, store_id):
        return {
            'store_id': store_id,
            'uptime_last_hour': 0,
            'uptime_last_day': 0,
            'uptime_last_week': 0,
            'downtime_last_hour': 0,
            'downtime_last_day': 0,
            'downtime_last_week': 0
        }

    
    async def _calculate_store_metrics_async(self, store_id: str, status_data: pd.DataFrame, 
                                           business_hours: pd.DataFrame, timezones: pd.DataFrame) -> Dict:
        """Calculate all metrics for a single store (Async wrapper)"""
        async with self._semaphore:  
            loop = asyncio.get_event_loop()
            
            metrics = await loop.run_in_executor(
                self.executor,
                self._calculate_store_metrics_sync,
                store_id, status_data, business_hours, timezones
            )
            
            return metrics
    
    def _calculate_store_metrics_sync(self, store_id: str, status_data: pd.DataFrame, 
                                    business_hours: pd.DataFrame, timezones: pd.DataFrame) -> Dict:
        """Calculate all metrics for a single store (Synchronous implementation)"""
        
        store_status = status_data[status_data['store_id'] == store_id].copy()
        store_business_hours = business_hours[business_hours['store_id'] == store_id]
        store_timezone = timezones[timezones['store_id'] == store_id]
        
        timezone_str = store_timezone['timezone_str'].iloc[0] if len(store_timezone) > 0 else 'America/Chicago'
        
        if len(store_business_hours) == 0:
            store_business_hours = self._create_247_business_hours(store_id)
        
        periods = {
            'hour': (self.current_timestamp - dt.timedelta(hours=1), self.current_timestamp),
            'day': (self.current_timestamp - dt.timedelta(days=1), self.current_timestamp),
            'week': (self.current_timestamp - dt.timedelta(weeks=1), self.current_timestamp)
        }
        
        metrics = {'store_id': store_id}
        
        for period_name, (start_time, end_time) in periods.items():
            uptime, downtime = self._calculate_period_metrics(
                store_status, store_business_hours, timezone_str, start_time, end_time
            )
            
            if period_name == 'hour':
                metrics[f'uptime_last_{period_name}'] = round(uptime, 2)  
                metrics[f'downtime_last_{period_name}'] = round(downtime, 2)  
            else:
                metrics[f'uptime_last_{period_name}'] = round(uptime / 60, 2) 
                metrics[f'downtime_last_{period_name}'] = round(downtime / 60, 2)
        
        return metrics
    
    def _create_247_business_hours(self, store_id: str) -> pd.DataFrame:
        """Create 24/7 business hours for stores with missing data"""
        data = []
        for day in range(7): 
            data.append({
                'store_id': store_id,
                'day_of_week': day,
                'start_time_local': '00:00:00',
                'end_time_local': '23:59:59'
            })
        return pd.DataFrame(data)
    
    def _calculate_period_metrics(self, store_status: pd.DataFrame, 
                                business_hours: pd.DataFrame, timezone_str: str,
                                start_time: dt.datetime, end_time: dt.datetime) -> Tuple[float, float]:
        """Calculate uptime and downtime for a specific time period"""
        
        try:
            tz = pytz.timezone(timezone_str)
        except:
            tz = pytz.timezone('America/Chicago')
        
        total_uptime = 0
        total_downtime = 0
        
        start_local = start_time.replace(tzinfo=pytz.UTC).astimezone(tz)
        end_local = end_time.replace(tzinfo=pytz.UTC).astimezone(tz)
        
        current_date = start_local.date()
        end_date = end_local.date()
        
        while current_date <= end_date:
            day_of_week = current_date.weekday() 
            
            day_hours = business_hours[business_hours['day_of_week'] == day_of_week]
            
            if len(day_hours) == 0:
                current_date += dt.timedelta(days=1)
                continue
            
            for _, hours in day_hours.iterrows():
                business_start = self._parse_time_to_datetime(current_date, hours['start_time_local'], tz)
                business_end = self._parse_time_to_datetime(current_date, hours['end_time_local'], tz)
                
                intersection_start = max(business_start, start_local)
                intersection_end = min(business_end, end_local)
                
                if intersection_start >= intersection_end:
                    continue
                
                segment_uptime, segment_downtime = self._calculate_segment_metrics(
                    store_status, intersection_start, intersection_end, tz
                )
                
                total_uptime += segment_uptime
                total_downtime += segment_downtime
            
            current_date += dt.timedelta(days=1)
        
        return total_uptime, total_downtime
    
    def _parse_time_to_datetime(self, date, time_val, tz) -> dt.datetime:
        """Convert date and time (str, datetime.time, or datetime.datetime) to timezone-aware datetime"""
        logger.debug(f"Processing time_val: {repr(time_val)} (type: {type(time_val)})")     
        if isinstance(time_val, str):
            time_parts = time_val.split(':')
            hour = int(time_parts[0])
            minute = int(time_parts[1])
            second = int(time_parts[2]) if len(time_parts) > 2 else 0
        elif isinstance(time_val, dt.time):
            hour = time_val.hour
            minute = time_val.minute
            second = time_val.second
        elif isinstance(time_val, (dt.datetime, pd.Timestamp)):
            hour = time_val.hour
            minute = time_val.minute
            second = time_val.second
        else:
            raise ValueError(f"Unsupported time value: {time_val} (type: {type(time_val)})")

        combined_dt = dt.datetime.combine(
            date, dt.time(hour=hour, minute=minute, second=second)
        )
        return tz.localize(combined_dt)


    def _calculate_segment_metrics(self, store_status: pd.DataFrame, 
                                 start_time: dt.datetime, end_time: dt.datetime, tz) -> Tuple[float, float]:
        """Calculate uptime/downtime for a specific business hours segment"""
        
        start_utc = start_time.astimezone(pytz.UTC)
        end_utc = end_time.astimezone(pytz.UTC)
        
        relevant_status = store_status[
            (store_status['timestamp_utc'] >= start_utc - dt.timedelta(hours=2)) &
            (store_status['timestamp_utc'] <= end_utc + dt.timedelta(hours=2))
        ].sort_values('timestamp_utc')
        
        if len(relevant_status) == 0:
            nearest_status = self._find_nearest_status(store_status, start_utc)
            if nearest_status == 'active':
                return (end_time - start_time).total_seconds() / 60, 0
            else:
                return 0, (end_time - start_time).total_seconds() / 60
        
        return self._interpolate_status(relevant_status, start_utc, end_utc)
    
    def _find_nearest_status(self, store_status: pd.DataFrame, target_time: dt.datetime) -> str:
        """Find the nearest status observation to a target time"""
        if len(store_status) == 0:
            return 'active' 
        
        store_status = store_status.copy()
        store_status['time_diff'] = abs((store_status['timestamp_utc'] - target_time).dt.total_seconds())
        
        nearest = store_status.loc[store_status['time_diff'].idxmin()]
        return nearest['status']
    
    def _interpolate_status(self, status_observations: pd.DataFrame, 
                          start_utc: dt.datetime, end_utc: dt.datetime) -> Tuple[float, float]:
        """Interpolate uptime/downtime based on status observations"""
        
        total_minutes = (end_utc - start_utc).total_seconds() / 60
        uptime_minutes = 0
        
        if len(status_observations) == 0:
            return 0, total_minutes
        
        status_observations = status_observations.sort_values('timestamp_utc')
        
        timeline = []
        
        first_obs = status_observations.iloc[0]
        if first_obs['timestamp_utc'] > start_utc:
            prev_status = self._find_nearest_status(status_observations, start_utc)
            timeline.append((start_utc, prev_status))
        
        for _, obs in status_observations.iterrows():
            if start_utc <= obs['timestamp_utc'] <= end_utc:
                timeline.append((obs['timestamp_utc'], obs['status']))
        
        timeline.append((end_utc, timeline[-1][1] if timeline else 'active'))
        
        for i in range(len(timeline) - 1):
            current_time, current_status = timeline[i]
            next_time, _ = timeline[i + 1]
            
            duration_minutes = (next_time - current_time).total_seconds() / 60
            
            if current_status == 'active':
                uptime_minutes += duration_minutes
        
        downtime_minutes = total_minutes - uptime_minutes
        
        return max(0, uptime_minutes), max(0, downtime_minutes)
