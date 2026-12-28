package `in`.newstally.app.widgets

import android.appwidget.AppWidgetManager
import android.content.ComponentName
import android.content.Context
import android.util.Log
import androidx.glance.appwidget.updateAll
import androidx.work.BackoffPolicy
import androidx.work.Constraints
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.ExistingWorkPolicy
import androidx.work.NetworkType
import androidx.work.OneTimeWorkRequestBuilder
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import `in`.newstally.app.data.NewsTallyRepository
import java.util.concurrent.TimeUnit
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.TimeoutCancellationException
import kotlinx.coroutines.withTimeout

/**
 * Refreshes the on-device cache for all active NewsTally Feed widgets outside Glance's render path.
 */
class NativeWidgetRefreshWorker(
    appContext: Context,
    workerParams: WorkerParameters,
) : CoroutineWorker(appContext, workerParams) {
    override suspend fun doWork(): Result {
        val result = try {
            val repo = NewsTallyRepository(applicationContext)
            val widgetIds = runCatching {
                AppWidgetManager.getInstance(applicationContext).getAppWidgetIds(
                    ComponentName(applicationContext, NewsTallyLatestWidgetReceiver::class.java),
                )
            }.getOrDefault(IntArray(0))
            val categories = NewsTallyWidgetPrefsStore.usedCategories(applicationContext, widgetIds)
            withTimeout(25_000L) {
                repo.homeFeed("All", limit = 50)
                categories.forEach { cat ->
                    if (cat.equals("Live", true)) {
                        runCatching { repo.refreshLiveWidgetFeed() }
                    } else if (!cat.equals("All", true)) {
                        runCatching { repo.homeFeed(cat, limit = 25) }
                    }
                }
            }
            Result.success()
        } catch (timeout: TimeoutCancellationException) {
            Log.w(TAG, "Latest News widget refresh timed out; retrying with cached content.", timeout)
            Result.retry()
        } catch (cancelled: CancellationException) {
            throw cancelled
        } catch (error: Exception) {
            Log.w(TAG, "Latest News widget refresh failed; showing cached content and retrying.", error)
            Result.retry()
        } finally {
            runCatching { NewsTallyLatestWidget().updateAll(applicationContext) }
                .onFailure { Log.w(TAG, "Could not redraw Latest News widget.", it) }
            runCatching { NewsTallySearchWidget().updateAll(applicationContext) }
                .onFailure { Log.w(TAG, "Could not redraw Search widget.", it) }
        }
        return result
    }

    companion object {
        private const val TAG = "NewsTallyWidgets"
        const val PERIODIC_NAME = "newstally-latest-widget-periodic"
        const val INITIAL_NAME = "newstally-latest-widget-initial"
        const val MANUAL_NAME = "newstally-latest-widget-manual"

        private fun connectedConstraints() = Constraints.Builder()
            .setRequiredNetworkType(NetworkType.CONNECTED)
            .build()

        fun schedule(context: Context) {
            val manager = WorkManager.getInstance(context.applicationContext)
            val periodic = PeriodicWorkRequestBuilder<NativeWidgetRefreshWorker>(30, TimeUnit.MINUTES)
                .setConstraints(connectedConstraints())
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS)
                .build()
            manager.enqueueUniquePeriodicWork(PERIODIC_NAME, ExistingPeriodicWorkPolicy.KEEP, periodic)
            enqueueNow(context)
        }

        fun enqueueNow(context: Context) {
            val request = OneTimeWorkRequestBuilder<NativeWidgetRefreshWorker>()
                .setConstraints(connectedConstraints())
                .setBackoffCriteria(BackoffPolicy.EXPONENTIAL, 30, TimeUnit.SECONDS)
                .build()
            WorkManager.getInstance(context.applicationContext)
                .enqueueUniqueWork(MANUAL_NAME, ExistingWorkPolicy.KEEP, request)
        }

        fun cancel(context: Context) {
            val manager = WorkManager.getInstance(context.applicationContext)
            manager.cancelUniqueWork(PERIODIC_NAME)
            manager.cancelUniqueWork(MANUAL_NAME)
        }
    }
}
