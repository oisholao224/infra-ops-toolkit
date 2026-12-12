# GCP VM Manager (OS Config) patch deployments: recurring, label-targeted, rolling.
terraform {
  required_version = ">= 1.6.0"
  required_providers {
    google = { source = "hashicorp/google", version = ">= 6.10, < 7.0" }
  }
}

variable "project_id" {
  type        = string
  description = "Project whose VMs are patched."
}

variable "deployments" {
  description = "Deployment ID => schedule and targeting."
  type = map(object({
    description     = string
    instance_labels = map(string)
    zones           = list(string)
    time_zone       = string
    week_ordinal    = number # 1-4, -1 = last
    day_of_week     = string # MONDAY..SUNDAY
    hours           = number
    minutes         = number
    duration        = string # e.g. "7200s"
    reboot_config   = string # DEFAULT | ALWAYS | NEVER
    zonal_percent   = number # rollout disruption budget per zone
    excludes        = optional(list(string), [])
  }))
}

resource "google_os_config_patch_deployment" "this" {
  for_each            = var.deployments
  project             = var.project_id
  patch_deployment_id = each.key
  description         = each.value.description
  duration            = each.value.duration

  instance_filter {
    zones = each.value.zones
    group_labels {
      labels = each.value.instance_labels
    }
  }

  patch_config {
    reboot_config = each.value.reboot_config
    apt {
      type     = "DIST"
      excludes = each.value.excludes
    }
    yum {
      security = true
      excludes = each.value.excludes
    }
  }

  recurring_schedule {
    time_zone {
      id = each.value.time_zone
    }
    time_of_day {
      hours   = each.value.hours
      minutes = each.value.minutes
    }
    monthly {
      week_day_of_month {
        week_ordinal = each.value.week_ordinal
        day_of_week  = each.value.day_of_week
      }
    }
  }

  rollout {
    mode = "ZONE_BY_ZONE"
    disruption_budget {
      percentage = each.value.zonal_percent
    }
  }
}
